import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/assignment.dart';
import '../models/child.dart';
import '../models/safety_event.dart';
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
    final token = await _authService.getParentToken();
    final json = await _apiClient.get('/parents/children', token: token);
    final list = json['children'] as List<dynamic>? ?? [];
    return list.map((e) => Child.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<Child> createChild({
    required String name,
    int? grade,
    String avatarType = 'cat',
    String teachingProfile = 'mentor',
    String safetyLevel = 'standard',
    String? customInstructions,
  }) async {
    final token = await _authService.getParentToken();
    final body = <String, dynamic>{
      'name': name.trim(),
      'avatar_type': avatarType,
      'teaching_profile': teachingProfile,
      'safety_level': safetyLevel,
    };
    if (grade != null) body['grade'] = grade;
    final instructions = customInstructions?.trim();
    if (instructions != null && instructions.isNotEmpty) {
      body['custom_instructions'] = instructions;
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
    String? teachingProfile,
    String? safetyLevel,
    String? customInstructions,
    bool? journalConsent,
  }) async {
    final token = await _authService.getParentToken();
    final body = <String, dynamic>{};
    if (name != null) body['name'] = name.trim();
    if (grade != null) body['grade'] = grade;
    if (avatarType != null) body['avatar_type'] = avatarType;
    if (teachingProfile != null) {
      body['teaching_profile'] = teachingProfile;
    }
    if (safetyLevel != null) {
      body['safety_level'] = safetyLevel;
    }
    if (customInstructions != null) {
      body['custom_instructions'] = customInstructions.trim().isEmpty
          ? null
          : customInstructions.trim();
    }
    if (journalConsent != null) {
      body['journal_consent'] = journalConsent;
    }

    final json = await _apiClient.patch(
      '/parents/children/$childId',
      token: token,
      body: body,
    );
    return Child.fromJson(json);
  }

  Future<Child> updateChildSettings(
    String childId, {
    required String teachingProfile,
    required String safetyLevel,
    String? customInstructions,
  }) async {
    final token = await _authService.getParentToken();
    final instructions = customInstructions?.trim();
    final json = await _apiClient.patch(
      '/parents/children/$childId',
      token: token,
      body: {
        'teaching_profile': teachingProfile,
        'safety_level': safetyLevel,
        'custom_instructions': instructions == null || instructions.isEmpty
            ? null
            : instructions,
      },
    );
    return Child.fromJson(json);
  }

  Future<SafetyEventPage> fetchSafetyEvents(
    String childId, {
    int limit = 20,
    int offset = 0,
  }) async {
    final token = await _authService.getParentToken();
    final json = await _apiClient.get(
      '/parents/children/$childId/safety-events',
      token: token,
      query: {'limit': '$limit', 'offset': '$offset'},
    );
    return SafetyEventPage.fromJson(json);
  }

  Future<void> deleteChild(String childId) async {
    final token = await _authService.getParentToken();
    await _apiClient.delete('/parents/children/$childId', token: token);
  }

  Future<void> revokeChildTokens(String childId) async {
    final token = await _authService.getParentToken();
    await _apiClient.post(
      '/parents/children/$childId/token/revoke',
      token: token,
    );
  }

  Future<AssignmentDraftBatch> suggestAssignmentTasks({
    required String childId,
    required String sourceSessionId,
    List<AssignmentDraft> rejected = const [],
    List<AssignmentDraft> accepted = const [],
  }) async {
    final token = await _authService.getParentToken();
    final json = await _apiClient.post(
      '/parents/children/$childId/assignments/suggest',
      token: token,
      body: {
        'source_session_id': sourceSessionId,
        'rejected': rejected.map((item) => item.toJson()).toList(),
        'accepted': accepted.map((item) => item.toJson()).toList(),
      },
    );
    return AssignmentDraftBatch.fromJson(json);
  }

  Future<Assignment> createAssignment({
    required String childId,
    required String sourceSessionId,
    required List<AssignmentDraft> tasks,
    String? title,
  }) async {
    final token = await _authService.getParentToken();
    final json = await _apiClient.post(
      '/parents/children/$childId/assignments',
      token: token,
      body: {
        'source_session_id': sourceSessionId,
        'tasks': tasks.map((item) => item.toJson()).toList(),
        if (title != null && title.trim().isNotEmpty) 'title': title.trim(),
      },
    );
    return Assignment.fromJson(json);
  }

  Future<AssignmentList> fetchAssignments(String childId) async {
    final token = await _authService.getParentToken();
    final json = await _apiClient.get(
      '/parents/children/$childId/assignments',
      token: token,
    );
    return AssignmentList.fromJson(json);
  }
}
