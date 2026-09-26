import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../models/child.dart';
import 'api_client.dart';
import 'auth_service.dart';

const _childTokenKey = 'child_access_token';
const _childIdKey = 'child_id';
const _childNameKey = 'child_name';
const _childGradeKey = 'child_grade';
const _childAvatarKey = 'child_avatar';
const _childStarsKey = 'child_stars';
const _childExpiresKey = 'child_token_expires_at';

final childSessionServiceProvider = Provider<ChildSessionService>((ref) {
  return ChildSessionService(
    apiClient: ref.watch(apiClientProvider),
    authService: ref.watch(authServiceProvider),
  );
});

class ChildSession {
  const ChildSession({
    required this.childId,
    required this.accessToken,
    required this.expiresAt,
    this.name,
    this.grade,
    this.avatarType,
    this.starsEarned = 0,
  });

  final String childId;
  final String accessToken;
  final DateTime expiresAt;
  final String? name;
  final int? grade;
  final String? avatarType;
  final int starsEarned;

  bool get isExpired => DateTime.now().isAfter(expiresAt);
}

class ChildSessionService {
  ChildSessionService({
    required ApiClient apiClient,
    required AuthService authService,
    FlutterSecureStorage? storage,
  }) : _apiClient = apiClient,
       _authService = authService,
       _storage = storage ?? const FlutterSecureStorage();

  final ApiClient _apiClient;
  final AuthService _authService;
  final FlutterSecureStorage _storage;

  Future<ChildToken> issueTokenFromParent(String childId) async {
    final parentToken = await _authService.getFirebaseIdToken();
    final json = await _apiClient.post(
      '/parents/children/$childId/token',
      token: parentToken,
    );
    return ChildToken.fromJson(json);
  }

  Future<void> saveChildSession({
    required ChildToken token,
    Child? child,
  }) async {
    final expiresAt = DateTime.now().add(Duration(seconds: token.expiresIn));
    await _storage.write(key: _childTokenKey, value: token.accessToken);
    await _storage.write(key: _childIdKey, value: token.childId);
    await _storage.write(
      key: _childExpiresKey,
      value: expiresAt.toIso8601String(),
    );
    if (child != null) {
      await _storage.write(key: _childNameKey, value: child.name);
      if (child.grade != null) {
        await _storage.write(
          key: _childGradeKey,
          value: child.grade.toString(),
        );
      }
      await _storage.write(key: _childAvatarKey, value: child.avatarType);
      await _storage.write(
        key: _childStarsKey,
        value: child.starsEarned.toString(),
      );
    }
    await _authService.saveRole(roleChild);
  }

  Future<void> saveChildSessionFromToken(String accessToken) async {
    final parts = accessToken.split('.');
    if (parts.length != 3) {
      throw FormatException('Некорректный JWT');
    }
    final payload =
        jsonDecode(utf8.decode(base64Url.decode(_normalizeBase64(parts[1]))))
            as Map<String, dynamic>;

    if (payload['type'] != 'child') {
      throw FormatException('Это не детский токен');
    }

    final childId = payload['sub'] as String;
    final exp = payload['exp'] as int;
    final expiresAt = DateTime.fromMillisecondsSinceEpoch(
      exp * 1000,
      isUtc: true,
    ).toLocal();

    await _storage.write(key: _childTokenKey, value: accessToken);
    await _storage.write(key: _childIdKey, value: childId);
    await _storage.write(
      key: _childExpiresKey,
      value: expiresAt.toIso8601String(),
    );
    await _authService.saveRole(roleChild);
    await syncChildProfile();
  }

  Future<void> syncChildProfile() async {
    final session = await loadSession();
    if (session == null || session.isExpired) return;

    try {
      final json = await _apiClient.get(
        '/chat/profile',
        token: session.accessToken,
      );
      final child = Child.fromJson(json);
      await _storage.write(key: _childNameKey, value: child.name);
      if (child.grade != null) {
        await _storage.write(
          key: _childGradeKey,
          value: child.grade.toString(),
        );
      }
      await _storage.write(key: _childAvatarKey, value: child.avatarType);
      await _storage.write(
        key: _childStarsKey,
        value: child.starsEarned.toString(),
      );
    } catch (_) {
      // Профиль необязателен для входа — чат всё равно работает.
    }
  }

  Future<ChildSession?> loadSession() async {
    final token = await _storage.read(key: _childTokenKey);
    final childId = await _storage.read(key: _childIdKey);
    final expiresRaw = await _storage.read(key: _childExpiresKey);
    if (token == null || childId == null || expiresRaw == null) return null;

    final name = await _storage.read(key: _childNameKey);
    final gradeRaw = await _storage.read(key: _childGradeKey);
    final avatar = await _storage.read(key: _childAvatarKey);
    final starsRaw = await _storage.read(key: _childStarsKey);

    return ChildSession(
      childId: childId,
      accessToken: token,
      expiresAt: DateTime.parse(expiresRaw),
      name: name,
      grade: gradeRaw == null ? null : int.tryParse(gradeRaw),
      avatarType: avatar,
      starsEarned: starsRaw == null ? 0 : int.tryParse(starsRaw) ?? 0,
    );
  }

  Future<void> clearSession() async {
    await _storage.delete(key: _childTokenKey);
    await _storage.delete(key: _childIdKey);
    await _storage.delete(key: _childNameKey);
    await _storage.delete(key: _childGradeKey);
    await _storage.delete(key: _childAvatarKey);
    await _storage.delete(key: _childStarsKey);
    await _storage.delete(key: _childExpiresKey);
    await _authService.clearRole();
  }

  String _normalizeBase64(String value) {
    final mod = value.length % 4;
    if (mod == 0) return value;
    return value.padRight(value.length + (4 - mod), '=');
  }
}
