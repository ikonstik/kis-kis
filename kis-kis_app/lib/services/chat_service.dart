import 'package:flutter_riverpod/flutter_riverpod.dart';

// ignore_for_file: use_null_aware_elements

import '../models/assignment.dart';
import '../models/chat_message.dart';
import '../models/chat_session.dart';
import 'api_client.dart';
import 'auth_service.dart';
import 'child_session_service.dart';

final chatServiceProvider = Provider<ChatService>((ref) {
  return ChatService(
    apiClient: ref.watch(apiClientProvider),
    authService: ref.watch(authServiceProvider),
    childSessionService: ref.watch(childSessionServiceProvider),
  );
});

class ChatService {
  ChatService({
    required this._apiClient,
    required this._authService,
    required this._childSessionService,
  });

  final ApiClient _apiClient;
  final AuthService _authService;
  final ChildSessionService _childSessionService;

  Future<String> _resolveToken({bool preferChild = false}) async {
    if (preferChild) {
      final session = await _childSessionService.loadSession();
      if (session != null && !session.isExpired) {
        return session.accessToken;
      }
    }
    final childSession = await _childSessionService.loadSession();
    if (childSession != null && !childSession.isExpired) {
      return childSession.accessToken;
    }
    return _authService.getFirebaseIdToken();
  }

  Future<List<ChatSession>> fetchSessions(
    String childId, {
    int limit = 20,
    int offset = 0,
    String kind = 'chat',
  }) async {
    final token = await _resolveToken();
    final json = await _apiClient.get(
      '/chat/sessions/$childId',
      token: token,
      query: {
        'limit': limit.toString(),
        'offset': offset.toString(),
        'kind': kind,
      },
    );
    final list = json['sessions'] as List<dynamic>? ?? [];
    return list
        .map((e) => ChatSession.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<ChatSession> updateSessionTitle({
    required String sessionId,
    required String title,
  }) async {
    final token = await _resolveToken(preferChild: true);
    final json = await _apiClient.patch(
      '/chat/sessions/$sessionId',
      token: token,
      body: {'title': title},
    );
    return ChatSession.fromJson(json);
  }

  Future<MessagePage> fetchMessages(
    String sessionId,
    String childId, {
    int limit = 50,
    String? beforeId,
  }) async {
    final token = await _resolveToken();
    final json = await _apiClient.get(
      '/chat/messages/$sessionId/$childId',
      token: token,
      query: {
        'limit': limit.toString(),
        if (beforeId != null) 'before_id': beforeId,
      },
    );
    return MessagePage.fromJson(json);
  }

  Future<ChatReply> sendMessage({
    required String childId,
    required String message,
    String? sessionId,
    String? sessionTitle,
  }) async {
    final token = await _resolveToken(preferChild: true);
    final json = await _apiClient.post(
      '/chat/messages',
      token: token,
      body: {
        'child_id': childId,
        'message': message,
        if (sessionId != null) 'session_id': sessionId,
        if (sessionTitle != null) 'session_title': sessionTitle,
      },
    );
    return ChatReply.fromJson(json);
  }

  Stream<StreamChunk> sendMessageStream({
    required String childId,
    required String message,
    String? sessionId,
    String? sessionTitle,
  }) async* {
    final token = await _resolveToken(preferChild: true);
    await for (final chunk in _apiClient.postStream(
      '/chat/messages/stream',
      token: token,
      body: {
        'child_id': childId,
        'message': message,
        if (sessionId != null) 'session_id': sessionId,
        if (sessionTitle != null) 'session_title': sessionTitle,
      },
    )) {
      yield StreamChunk.fromJson(chunk);
    }
  }

  Future<AssignmentProgress> fetchAssignmentProgress({
    required String sessionId,
    required String childId,
  }) async {
    final token = await _resolveToken(preferChild: true);
    final json = await _apiClient.get(
      '/chat/assignments/$sessionId/progress',
      token: token,
      query: {'child_id': childId},
    );
    return AssignmentProgress.fromJson(json);
  }

  Future<AssignmentSkipResult> skipAssignmentTask({
    required String sessionId,
    required String childId,
  }) async {
    final token = await _resolveToken(preferChild: true);
    final json = await _apiClient.post(
      '/chat/assignments/$sessionId/skip',
      token: token,
      body: {'child_id': childId},
    );
    return AssignmentSkipResult.fromJson(json);
  }
}

class StreamChunk {
  const StreamChunk({
    this.content = '',
    required this.done,
    this.sessionId,
    this.tokensUsed,
    this.modelUsed,
    this.error,
    this.sessionTitle,
    this.parentSummary,
    this.safetyNotes,
    this.starsEarned,
    this.attempts,
    this.canSkip,
    this.taskPosition,
    this.tasksTotal,
  });

  factory StreamChunk.fromJson(Map<String, dynamic> json) {
    return StreamChunk(
      content: json['content'] as String? ?? '',
      done: json['done'] as bool? ?? false,
      sessionId: json['session_id'] as String?,
      tokensUsed: json['tokens_used'] as int?,
      modelUsed: json['model_used'] as String?,
      error: json['error'] as String?,
      sessionTitle: json['session_title'] as String?,
      parentSummary: json['parent_summary'] as String?,
      safetyNotes: json['safety_notes'] as String?,
      starsEarned: json['stars_earned'] as int?,
      attempts: json['attempts'] as int?,
      canSkip: json['can_skip'] as bool?,
      taskPosition: json['task_position'] as int?,
      tasksTotal: json['tasks_total'] as int?,
    );
  }

  final String content;
  final bool done;
  final String? sessionId;
  final int? tokensUsed;
  final String? modelUsed;
  final String? error;
  final String? sessionTitle;
  final String? parentSummary;
  final String? safetyNotes;
  final int? starsEarned;
  final int? attempts;
  final bool? canSkip;
  final int? taskPosition;
  final int? tasksTotal;
}
