import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../models/api_exception.dart';
import '../models/user.dart';
import 'api_client.dart';

const _roleKey = 'app_role';
const _parentTokenKey = 'parent_access_token';
const roleParent = 'parent';
const roleChild = 'child';

final apiClientProvider = Provider<ApiClient>((ref) {
  final client = ApiClient();
  ref.onDispose(client.dispose);
  return client;
});

final authServiceProvider = Provider<AuthService>((ref) {
  return AuthService(apiClient: ref.watch(apiClientProvider));
});

class AuthService {
  AuthService({
    required ApiClient apiClient,
    FlutterSecureStorage? storage,
  }) : _apiClient = apiClient,
       _storage = storage ?? const FlutterSecureStorage();

  final ApiClient _apiClient;
  final FlutterSecureStorage _storage;
  String? _accessToken;
  bool _loaded = false;

  Future<void> _ensureLoaded() async {
    if (_loaded) return;
    _accessToken = await _storage.read(key: _parentTokenKey);
    _loaded = true;
  }

  Future<bool> hasParentSession() async {
    await _ensureLoaded();
    return _accessToken != null && _accessToken!.isNotEmpty;
  }

  Future<String> getParentToken() async {
    await _ensureLoaded();
    if (_accessToken == null || _accessToken!.isEmpty) {
      throw StateError('Пользователь не авторизован');
    }
    return _accessToken!;
  }

  Future<void> _storeToken(String token) async {
    _accessToken = token;
    _loaded = true;
    await _storage.write(key: _parentTokenKey, value: token);
  }

  Future<void> _clearToken() async {
    _accessToken = null;
    _loaded = true;
    await _storage.delete(key: _parentTokenKey);
  }

  Future<AppUser> fetchCurrentUser() async {
    final token = await getParentToken();
    final json = await _apiClient.get('/auth/me', token: token);
    return AppUser.fromJson(json);
  }

  Future<AppUser> signIn(String email, String password) async {
    try {
      final json = await _apiClient.post(
        '/auth/login',
        body: {'email': email.trim(), 'password': password},
      );
      await _storeToken(json['access_token'] as String);
      return AppUser.fromJson(json['user'] as Map<String, dynamic>);
    } on ApiException catch (e) {
      if (e.statusCode == 401) {
        throw ApiException(
          'Неверный email или пароль',
          statusCode: e.statusCode,
        );
      }
      rethrow;
    }
  }

  Future<AppUser> register(
    String email,
    String password, {
    required bool parentConsent,
    required bool legalRepConsent,
    bool journalConsent = false,
  }) async {
    try {
      final json = await _apiClient.post(
        '/auth/register',
        body: {
          'email': email.trim(),
          'password': password,
          'parent_consent': parentConsent,
          'legal_rep_consent': legalRepConsent,
          'journal_consent': journalConsent,
        },
      );
      await _storeToken(json['access_token'] as String);
      return AppUser.fromJson(json['user'] as Map<String, dynamic>);
    } on ApiException catch (e) {
      if (e.statusCode == 409) {
        throw ApiException(
          'Этот email уже зарегистрирован',
          statusCode: e.statusCode,
        );
      }
      rethrow;
    }
  }

  Future<void> clearRole() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_roleKey);
  }

  Future<AppUser> updateProfile({
    String? email,
    String? password,
    String? currentPassword,
  }) async {
    final token = await getParentToken();
    final body = <String, dynamic>{};
    if (email != null) body['email'] = email.trim();
    if (password != null) body['password'] = password;
    if (currentPassword != null) body['current_password'] = currentPassword;
    final json = await _apiClient.patch('/auth/me', token: token, body: body);
    return AppUser.fromJson(json);
  }

  Future<AppUser> setProcessingRestricted({required bool restricted}) async {
    final token = await getParentToken();
    final path = restricted
        ? '/auth/processing/restrict'
        : '/auth/processing/unrestrict';
    final json = await _apiClient.post(path, token: token);
    return AppUser.fromJson(json);
  }

  Future<void> deleteAccount() async {
    final token = await getParentToken();
    await _apiClient.delete('/auth/me', token: token);
    await signOut();
  }

  Future<void> signOut() async {
    await _clearToken();
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_roleKey);
  }

  Future<void> saveRole(String role) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_roleKey, role);
  }

  Future<String?> loadRole() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_roleKey);
  }
}
