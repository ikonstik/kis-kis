import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/assignment.dart';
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
  ParentService({required this._apiClient, required this._authService});

  final ApiClient _apiClient;
  final AuthService _authService;

  Future<List<Child>> fetchChildren() async {
    final token = await _authService.getFirebaseIdToken();
    final json = await _apiClient.get('/parents/children', token: token);
    final list = json['children'] as List<dynamic>? ?? [];
    return list.map((e) => Child.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<Child> createChild({
    required String name,
    int? grade,
    String avatarType = 'cat',
    String contentFilterMode = 'school',
    String? customContentRule,
  }) async {
    final token = await _authService.getFirebaseIdToken();
    final body = <String, dynamic>{
      'name': name.trim(),
      'avatar_type': avatarType,
      'content_filter_mode': contentFilterMode,
    };
    if (grade != null) body['grade'] = grade;
    if (customContentRule != null) {
      body['custom_content_rule'] = customContentRule;
    }

    final json = await _apiClient.post(
      '/parents/children',
      token: token,
      body: body,
    );
    return Child.fromJson(json);
  }

  Future<Child> updateChild(
    String childId, {
    String? name,
    int? grade,
    String? avatarType,
    String? contentFilterMode,
    String? customContentRule,
  }) async {
    final token = await _authService.getFirebaseIdToken();
    final body = <String, dynamic>{};
    if (name != null) body['name'] = name.trim();
    if (grade != null) body['grade'] = grade;
    if (avatarType != null) body['avatar_type'] = avatarType;
    if (contentFilterMode != null) {
      body['content_filter_mode'] = contentFilterMode;
    }
    if (customContentRule != null) {
      body['custom_content_rule'] = customContentRule.trim().isEmpty
          ? null
          : customContentRule.trim();
    } else if (contentFilterMode != null && contentFilterMode != 'custom') {
      body['custom_content_rule'] = null;
    }

    final json = await _apiClient.patch(
      '/parents/children/$childId',
      token: token,
      body: body,
    );
    return Child.fromJson(json);
  }

  Future<void> deleteChild(String childId) async {
    final token = await _authService.getFirebaseIdToken();
    await _apiClient.delete('/parents/children/$childId', token: token);
  }

  Future<void> revokeChildTokens(String childId) async {
    final token = await _authService.getFirebaseIdToken();
    await _apiClient.post(
      '/parents/children/$childId/token/revoke',
      token: token,
    );
  }

  Future<Assignment> createAssignment({
    required String childId,
    required String sourceSessionId,
    String? parentInstructions,
  }) async {
    final token = await _authService.getFirebaseIdToken();
    final instructions = parentInstructions?.trim();
    final json = await _apiClient.post(
      '/parents/children/$childId/assignments',
      token: token,
      body: {
        'source_session_id': sourceSessionId,
        if (instructions != null && instructions.isNotEmpty)
          'parent_instructions': instructions,
      },
    );
    return Assignment.fromJson(json);
  }

  Future<AssignmentList> fetchAssignments(String childId) async {
    final token = await _authService.getFirebaseIdToken();
    final json = await _apiClient.get(
      '/parents/children/$childId/assignments',
      token: token,
    );
    return AssignmentList.fromJson(json);
  }
}
