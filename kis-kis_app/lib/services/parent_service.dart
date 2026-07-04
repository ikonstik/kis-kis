import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/child.dart';
import 'api_client.dart';
import 'auth_service.dart';

final parentServiceProvider = Provider<ParentService>((ref) {
  return ParentService(
    apiClient: ref.watch(apiClientProvider),
    authService: ref.watch(authServiceProvider),
  );
});

class ParentService {
  ParentService({
    required ApiClient apiClient,
    required AuthService authService,
  })  : _apiClient = apiClient,
        _authService = authService;

  final ApiClient _apiClient;
  final AuthService _authService;

  Future<List<Child>> fetchChildren() async {
    final token = await _authService.getFirebaseIdToken();
    final json = await _apiClient.get('/parents/children', token: token);
    final list = json['children'] as List<dynamic>? ?? [];
    return list
        .map((e) => Child.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<Child> createChild({
    required String name,
    int? grade,
    String avatarType = 'cat',
  }) async {
    final token = await _authService.getFirebaseIdToken();
    final json = await _apiClient.post(
      '/parents/children',
      token: token,
      body: {
        'name': name.trim(),
        if (grade != null) 'grade': grade,
        'avatar_type': avatarType,
      },
    );
    return Child.fromJson(json);
  }

  Future<Child> updateChild(
    String childId, {
    String? name,
    int? grade,
    String? avatarType,
  }) async {
    final token = await _authService.getFirebaseIdToken();
    final body = <String, dynamic>{};
    if (name != null) body['name'] = name.trim();
    if (grade != null) body['grade'] = grade;
    if (avatarType != null) body['avatar_type'] = avatarType;

    final json = await _apiClient.patch(
      '/parents/children/$childId',
      token: token,
      body: body,
    );
    return Child.fromJson(json);
  }

  Future<void> deleteChild(String childId) async {
    final token = await _authService.getFirebaseIdToken();
    await _apiClient.delete(
      '/parents/children/$childId',
      token: token,
    );
  }
}
