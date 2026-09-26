import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/api_exception.dart';
import '../models/chat_message.dart';
import '../models/chat_session.dart';
import '../providers/app_providers.dart';
import '../services/chat_service.dart';
import '../services/child_session_service.dart';
import '../widgets/cat_avatar.dart';

final chatControllerProvider = NotifierProvider<ChatController, ChatState>(
  ChatController.new,
);

class ChatState {
  const ChatState({
    this.messages = const [],
    this.sessionId,
    this.isLoading = false,
    this.isSending = false,
    this.isSkipping = false,
    this.error,
    this.avatarState = AvatarState.idle,
    this.hasMore = false,
    this.nextBeforeId,
    this.sessions = const [],
    this.sessionKind = 'chat',
    this.assignmentAttempts = 0,
    this.canSkip = false,
    this.taskPosition,
    this.tasksTotal = 0,
  });

  final List<ChatMessage> messages;
  final String? sessionId;
  final List<ChatSession> sessions;
  final bool isLoading;
  final bool isSending;
  final bool isSkipping;
  final String? error;
  final AvatarState avatarState;
  final bool hasMore;
  final String? nextBeforeId;
  final String sessionKind;
  final int assignmentAttempts;
  final bool canSkip;
  final int? taskPosition;
  final int tasksTotal;

  ChatState copyWith({
    List<ChatMessage>? messages,
    String? sessionId,
    bool? isLoading,
    bool? isSending,
    bool? isSkipping,
    String? error,
    AvatarState? avatarState,
    bool? hasMore,
    String? nextBeforeId,
    List<ChatSession>? sessions,
    String? sessionKind,
    int? assignmentAttempts,
    bool? canSkip,
    int? taskPosition,
    int? tasksTotal,
    bool clearSessionId = false,
    bool clearNextBeforeId = false,
    bool clearError = false,
    bool clearAssignmentProgress = false,
  }) {
    return ChatState(
      messages: messages ?? this.messages,
      sessionId: clearSessionId ? null : (sessionId ?? this.sessionId),
      isLoading: isLoading ?? this.isLoading,
      isSending: isSending ?? this.isSending,
      isSkipping: isSkipping ?? this.isSkipping,
      error: clearError ? null : (error ?? this.error),
      avatarState: avatarState ?? this.avatarState,
      hasMore: hasMore ?? this.hasMore,
      nextBeforeId: clearNextBeforeId
          ? null
          : (nextBeforeId ?? this.nextBeforeId),
      sessions: sessions ?? this.sessions,
      sessionKind: sessionKind ?? this.sessionKind,
      assignmentAttempts: clearAssignmentProgress
          ? 0
          : (assignmentAttempts ?? this.assignmentAttempts),
      canSkip: clearAssignmentProgress ? false : (canSkip ?? this.canSkip),
      taskPosition: clearAssignmentProgress
          ? null
          : (taskPosition ?? this.taskPosition),
      tasksTotal: clearAssignmentProgress ? 0 : (tasksTotal ?? this.tasksTotal),
    );
  }
}

class ChatController extends Notifier<ChatState> {
  late final ChatService _chatService;
  late final ChildSessionService _childSessionService;
  var _messageRunId = 0;
  var _stopResponseRequested = false;
  var _skipInFlight = false;

  @override
  ChatState build() {
    _chatService = ref.watch(chatServiceProvider);
    _childSessionService = ref.watch(childSessionServiceProvider);
    return const ChatState();
  }

  Future<void> loadActiveSession({String kind = 'chat'}) async {
    final session = await _childSessionService.loadSession();
    if (session == null) return;

    state = state.copyWith(
      isLoading: true,
      clearError: true,
      sessionKind: kind,
    );
    try {
      final sessions = await _chatService.fetchSessions(
        session.childId,
        kind: kind,
      );
      final active =
          sessions.where((s) => s.isActive).firstOrNull ??
          (sessions.isNotEmpty ? sessions.first : null);

      if (active == null) {
        state = state.copyWith(
          isLoading: false,
          messages: [],
          sessions: sessions,
          clearSessionId: true,
          clearAssignmentProgress: true,
        );
        return;
      }

      final page = await _chatService.fetchMessages(active.id, session.childId);
      final progress = kind == 'assignment'
          ? await _chatService.fetchAssignmentProgress(
              sessionId: active.id,
              childId: session.childId,
            )
          : null;

      state = state.copyWith(
        isLoading: false,
        sessionId: active.id,
        messages: page.messages,
        hasMore: page.hasMore,
        nextBeforeId: page.nextBeforeId,
        clearNextBeforeId: page.nextBeforeId == null,
        sessions: sessions,
        assignmentAttempts: progress?.attempts,
        canSkip: progress?.canSkip,
        taskPosition: progress?.taskPosition,
        tasksTotal: progress?.tasksTotal,
        clearAssignmentProgress: progress == null,
      );
    } catch (e) {
      state = state.copyWith(isLoading: false, error: _formatError(e));
    }
  }

  Future<void> selectSession(String sessionId) async {
    if (state.sessionId == sessionId || state.isSending || state.isSkipping) {
      return;
    }
    final session = await _childSessionService.loadSession();
    if (session == null) return;

    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final page = await _chatService.fetchMessages(sessionId, session.childId);
      final progress = state.sessionKind == 'assignment'
          ? await _chatService.fetchAssignmentProgress(
              sessionId: sessionId,
              childId: session.childId,
            )
          : null;
      state = state.copyWith(
        isLoading: false,
        sessionId: sessionId,
        messages: page.messages,
        hasMore: page.hasMore,
        nextBeforeId: page.nextBeforeId,
        clearNextBeforeId: page.nextBeforeId == null,
        assignmentAttempts: progress?.attempts,
        canSkip: progress?.canSkip,
        taskPosition: progress?.taskPosition,
        tasksTotal: progress?.tasksTotal,
        clearAssignmentProgress: progress == null,
      );
    } catch (e) {
      state = state.copyWith(isLoading: false, error: _formatError(e));
    }
  }

  void startNewChat() {
    if (state.isSending || state.sessionKind == 'assignment') return;
    state = state.copyWith(
      messages: [],
      clearSessionId: true,
      hasMore: false,
      clearNextBeforeId: true,
      avatarState: AvatarState.idle,
      clearError: true,
      clearAssignmentProgress: true,
    );
  }

  Future<void> loadOlderMessages() async {
    if (!state.hasMore ||
        state.nextBeforeId == null ||
        state.sessionId == null) {
      return;
    }
    final session = await _childSessionService.loadSession();
    if (session == null) return;

    try {
      final page = await _chatService.fetchMessages(
        state.sessionId!,
        session.childId,
        beforeId: state.nextBeforeId,
      );
      state = state.copyWith(
        messages: [...page.messages, ...state.messages],
        hasMore: page.hasMore,
        nextBeforeId: page.nextBeforeId,
      );
    } catch (e) {
      state = state.copyWith(error: _formatError(e));
    }
  }

  Future<void> sendMessage(String text) async {
    final trimmed = text.trim();
    if (trimmed.isEmpty || state.isSending) return;

    final session = await _childSessionService.loadSession();
    if (session == null) {
      state = state.copyWith(error: 'Сессия ребёнка не найдена');
      return;
    }
    if (state.sessionKind == 'assignment' && state.sessionId == null) {
      state = state.copyWith(error: 'Сначала выбери задание');
      return;
    }

    final userMessage = ChatMessage(
      id: 'local-${DateTime.now().millisecondsSinceEpoch}',
      chatSessionId: state.sessionId ?? '',
      content: trimmed,
      role: MessageRole.user,
      createdAt: DateTime.now(),
    );

    final assistantPlaceholder = ChatMessage(
      id: 'stream-${DateTime.now().millisecondsSinceEpoch}',
      chatSessionId: state.sessionId ?? '',
      content: '',
      role: MessageRole.assistant,
      createdAt: DateTime.now(),
      isStreaming: true,
    );

    state = state.copyWith(
      messages: [...state.messages, userMessage, assistantPlaceholder],
      isSending: true,
      avatarState: AvatarState.thinking,
      clearError: true,
    );

    final runId = ++_messageRunId;
    _stopResponseRequested = false;

    try {
      var replyText = '';
      String? sessionId = state.sessionId;
      final isNewChat = sessionId == null;
      StreamChunk? doneChunk;

      await for (final chunk in _chatService.sendMessageStream(
        childId: session.childId,
        message: trimmed,
        sessionId: state.sessionId,
        sessionTitle: isNewChat && state.sessionKind != 'assignment'
            ? 'Новый чат'
            : null,
      )) {
        if (_stopResponseRequested || runId != _messageRunId) {
          break;
        }
        if (chunk.error != null) {
          throw Exception(chunk.error);
        }
        if (chunk.sessionId != null) {
          sessionId = chunk.sessionId;
        }
        if (chunk.attempts != null ||
            chunk.canSkip != null ||
            chunk.taskPosition != null ||
            chunk.tasksTotal != null) {
          state = state.copyWith(
            assignmentAttempts: chunk.attempts,
            canSkip: chunk.canSkip,
            taskPosition: chunk.taskPosition,
            tasksTotal: chunk.tasksTotal,
          );
        }
        if (chunk.content.isNotEmpty) {
          for (final rune in chunk.content.runes) {
            if (_stopResponseRequested || runId != _messageRunId) {
              break;
            }
            replyText += String.fromCharCode(rune);
            state = state.copyWith(
              avatarState: AvatarState.talking,
              sessionId: sessionId,
              messages: [
                ...state.messages.sublist(0, state.messages.length - 1),
                assistantPlaceholder.copyWith(content: replyText),
              ],
            );
            await Future<void>.delayed(const Duration(milliseconds: 6));
          }
        }
        if (_stopResponseRequested || runId != _messageRunId) {
          break;
        }
        if (chunk.done) {
          doneChunk = chunk;
          break;
        }
      }

      if (_stopResponseRequested || runId != _messageRunId) {
        return;
      }

      final updatedSessions = sessionId != null && doneChunk != null
          ? _upsertSessionFromChunk(
              sessions: state.sessions,
              childId: session.childId,
              sessionId: sessionId,
              sessionTitle: doneChunk.sessionTitle,
              parentSummary: doneChunk.parentSummary,
              safetyNotes: doneChunk.safetyNotes,
            )
          : state.sessions;

      state = state.copyWith(
        isSending: false,
        sessionId: sessionId,
        avatarState: AvatarState.happy,
        sessions: updatedSessions,
        messages: [
          ...state.messages.sublist(0, state.messages.length - 1),
          assistantPlaceholder.copyWith(
            content: replyText.isEmpty ? '...' : replyText,
            isStreaming: false,
          ),
        ],
      );

      if (doneChunk?.starsEarned != null) {
        await _childSessionService.syncChildProfile();
        ref.invalidate(childSessionProvider);
      }

      Future.delayed(const Duration(seconds: 2), () {
        state = state.copyWith(avatarState: AvatarState.idle);
      });
    } catch (e) {
      if (_stopResponseRequested || runId != _messageRunId) {
        return;
      }
      state = state.copyWith(
        isSending: false,
        avatarState: AvatarState.idle,
        error: _formatError(e),
        messages: state.messages
            .where((m) => m.id != assistantPlaceholder.id)
            .toList(),
      );
    }
  }

  Future<void> skipCurrentTask() async {
    if (_skipInFlight ||
        state.isSkipping ||
        state.isSending ||
        state.sessionKind != 'assignment' ||
        !state.canSkip ||
        state.sessionId == null) {
      return;
    }

    _skipInFlight = true;
    state = state.copyWith(isSkipping: true, clearError: true);
    final childSession = await _childSessionService.loadSession();
    if (childSession == null) {
      _skipInFlight = false;
      state = state.copyWith(
        isSkipping: false,
        error: 'Сессия ребёнка не найдена',
      );
      return;
    }

    try {
      final result = await _chatService.skipAssignmentTask(
        sessionId: state.sessionId!,
        childId: childSession.childId,
      );
      final now = DateTime.now();
      final skippedMessage = ChatMessage(
        id: 'skip-${now.microsecondsSinceEpoch}',
        chatSessionId: state.sessionId!,
        content: 'Пропустить задание',
        role: MessageRole.user,
        createdAt: now,
      );
      final replyMessage = ChatMessage(
        id: 'skip-reply-${now.microsecondsSinceEpoch}',
        chatSessionId: state.sessionId!,
        content: result.reply.isEmpty
            ? 'Хорошо, переходим к следующему заданию.'
            : result.reply,
        role: MessageRole.assistant,
        createdAt: now,
      );
      state = state.copyWith(
        isSkipping: false,
        messages: [...state.messages, skippedMessage, replyMessage],
        assignmentAttempts: result.progress.attempts,
        canSkip: result.progress.canSkip,
        taskPosition: result.progress.taskPosition,
        tasksTotal: result.progress.tasksTotal,
        avatarState: AvatarState.happy,
      );
    } catch (e) {
      state = state.copyWith(
        isSkipping: false,
        error: _formatError(e),
        avatarState: AvatarState.idle,
      );
    } finally {
      _skipInFlight = false;
    }
  }

  void stopResponse() {
    if (!state.isSending) return;
    _stopResponseRequested = true;
    _messageRunId++;

    final messages = [...state.messages];
    if (messages.isNotEmpty && messages.last.role == MessageRole.assistant) {
      messages[messages.length - 1] = messages.last.copyWith(
        isStreaming: false,
      );
    }

    state = state.copyWith(
      isSending: false,
      avatarState: AvatarState.idle,
      messages: messages,
    );
  }

  String _formatError(Object error) {
    if (error is ApiException) return error.message;
    return error.toString();
  }

  List<ChatSession> _upsertSessionFromChunk({
    required List<ChatSession> sessions,
    required String childId,
    required String sessionId,
    String? sessionTitle,
    String? parentSummary,
    String? safetyNotes,
  }) {
    final now = DateTime.now();
    final index = sessions.indexWhere((session) => session.id == sessionId);
    if (index >= 0) {
      final existing = sessions[index];
      final updated = ChatSession(
        id: existing.id,
        childId: existing.childId,
        title: sessionTitle ?? existing.title,
        subject: existing.subject,
        parentSummary: parentSummary ?? existing.parentSummary,
        safetyNotes: safetyNotes ?? existing.safetyNotes,
        kind: existing.kind,
        isActive: existing.isActive,
        createdAt: existing.createdAt,
        updatedAt: now,
      );
      return [
        ...sessions.sublist(0, index),
        updated,
        ...sessions.sublist(index + 1),
      ];
    }

    return [
      ChatSession(
        id: sessionId,
        childId: childId,
        title: sessionTitle ?? 'Новый чат',
        parentSummary: parentSummary,
        safetyNotes: safetyNotes,
        kind: state.sessionKind,
        isActive: true,
        createdAt: now,
        updatedAt: now,
      ),
      ...sessions,
    ];
  }

  void reset() {
    state = const ChatState();
  }
}
