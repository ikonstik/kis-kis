import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/api_exception.dart';
import '../models/chat_message.dart';
import '../models/chat_session.dart';
import '../services/chat_service.dart';
import '../services/child_session_service.dart';
import '../widgets/cat_avatar.dart';

final chatControllerProvider =
    NotifierProvider<ChatController, ChatState>(ChatController.new);

class ChatState {
  const ChatState({
    this.messages = const [],
    this.sessionId,
    this.isLoading = false,
    this.isSending = false,
    this.error,
    this.avatarState = AvatarState.idle,
    this.hasMore = false,
    this.nextBeforeId,
    this.sessions = const [],
  });

  final List<ChatMessage> messages;
  final String? sessionId;
  final List<ChatSession> sessions;
  final bool isLoading;
  final bool isSending;
  final String? error;
  final AvatarState avatarState;
  final bool hasMore;
  final String? nextBeforeId;

  ChatState copyWith({
    List<ChatMessage>? messages,
    String? sessionId,
    bool? isLoading,
    bool? isSending,
    String? error,
    AvatarState? avatarState,
    bool? hasMore,
    String? nextBeforeId,
    List<ChatSession>? sessions,
    bool clearSessionId = false,
    bool clearNextBeforeId = false,
    bool clearError = false,
  }) {
    return ChatState(
      messages: messages ?? this.messages,
      sessionId: clearSessionId ? null : (sessionId ?? this.sessionId),
      isLoading: isLoading ?? this.isLoading,
      isSending: isSending ?? this.isSending,
      error: clearError ? null : (error ?? this.error),
      avatarState: avatarState ?? this.avatarState,
      hasMore: hasMore ?? this.hasMore,
      nextBeforeId:
          clearNextBeforeId ? null : (nextBeforeId ?? this.nextBeforeId),
      sessions: sessions ?? this.sessions,
    );
  }
}

class ChatController extends Notifier<ChatState> {
  late final ChatService _chatService;
  late final ChildSessionService _childSessionService;

  @override
  ChatState build() {
    _chatService = ref.watch(chatServiceProvider);
    _childSessionService = ref.watch(childSessionServiceProvider);
    return const ChatState();
  }

  Future<void> loadActiveSession() async {
    final session = await _childSessionService.loadSession();
    if (session == null) return;

    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final sessions = await _chatService.fetchSessions(session.childId);
      final active = sessions.where((s) => s.isActive).firstOrNull ??
          (sessions.isNotEmpty ? sessions.first : null);

      if (active == null) {
        state = state.copyWith(
          isLoading: false,
          messages: [],
          sessions: sessions,
          clearSessionId: true,
        );
        return;
      }

      final page = await _chatService.fetchMessages(
        active.id,
        session.childId,
      );

      state = state.copyWith(
        isLoading: false,
        sessionId: active.id,
        messages: page.messages,
        hasMore: page.hasMore,
        nextBeforeId: page.nextBeforeId,
        clearNextBeforeId: page.nextBeforeId == null,
        sessions: sessions,
      );
    } catch (e) {
      state = state.copyWith(isLoading: false, error: _formatError(e));
    }
  }

  Future<void> selectSession(String sessionId) async {
    if (state.sessionId == sessionId || state.isSending) return;
    final session = await _childSessionService.loadSession();
    if (session == null) return;

    state = state.copyWith(isLoading: true, clearError: true);
    try {
      final page = await _chatService.fetchMessages(sessionId, session.childId);
      state = state.copyWith(
        isLoading: false,
        sessionId: sessionId,
        messages: page.messages,
        hasMore: page.hasMore,
        nextBeforeId: page.nextBeforeId,
        clearNextBeforeId: page.nextBeforeId == null,
      );
    } catch (e) {
      state = state.copyWith(isLoading: false, error: _formatError(e));
    }
  }

  void startNewChat() {
    if (state.isSending) return;
    state = state.copyWith(
      messages: [],
      clearSessionId: true,
      hasMore: false,
      clearNextBeforeId: true,
      avatarState: AvatarState.idle,
      clearError: true,
    );
  }

  Future<void> loadOlderMessages() async {
    if (!state.hasMore || state.nextBeforeId == null || state.sessionId == null) {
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

    try {
      var replyText = '';
      String? sessionId = state.sessionId;
      final isNewChat = sessionId == null;

      await for (final chunk in _chatService.sendMessageStream(
        childId: session.childId,
        message: trimmed,
        sessionId: state.sessionId,
        sessionTitle: isNewChat ? 'Новый чат' : null,
      )) {
        if (chunk.error != null) {
          throw Exception(chunk.error);
        }
        if (chunk.sessionId != null) {
          sessionId = chunk.sessionId;
        }
        if (chunk.content.isNotEmpty) {
          replyText += chunk.content;
          state = state.copyWith(
            avatarState: AvatarState.talking,
            sessionId: sessionId,
            messages: [
              ...state.messages.sublist(0, state.messages.length - 1),
              assistantPlaceholder.copyWith(content: replyText),
            ],
          );
        }
        if (chunk.done) break;
      }

      state = state.copyWith(
        isSending: false,
        sessionId: sessionId,
        avatarState: AvatarState.happy,
        messages: [
          ...state.messages.sublist(0, state.messages.length - 1),
          assistantPlaceholder.copyWith(
            content: replyText.isEmpty ? '...' : replyText,
            isStreaming: false,
          ),
        ],
      );

      if (sessionId != null) {
        try {
          if (isNewChat) {
            await _chatService.updateSessionTitle(
              sessionId: sessionId,
              title: _buildSessionTitle(replyText, trimmed),
            );
          }

          if (isNewChat || state.sessions.every((s) => s.id != sessionId)) {
            final sessions = await _chatService.fetchSessions(session.childId);
            state = state.copyWith(sessions: sessions);
          }
        } catch (_) {
          // История чата уже сохранена; ошибка заголовка не должна скрывать ответ.
        }
      }

      Future.delayed(const Duration(seconds: 2), () {
        state = state.copyWith(avatarState: AvatarState.idle);
      });
    } catch (e) {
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

  String _formatError(Object error) {
    if (error is ApiException) return error.message;
    return error.toString();
  }

  String _buildSessionTitle(String assistantReply, String userMessage) {
    final source = assistantReply.trim().isNotEmpty ? assistantReply : userMessage;
    final cleaned = source
        .replaceAll(RegExp(r'[`*_#>\[\]()]'), '')
        .replaceAll(RegExp(r'^\s*[-•]\s*', multiLine: true), '')
        .replaceAll(RegExp(r'\b\d+\.\s*'), '')
        .replaceAll(RegExp(r'\s+'), ' ')
        .trim();
    if (cleaned.isEmpty) return 'Новый чат';

    final sentence = cleaned
        .split(RegExp(r'(?<=[.!?])\s+'))
        .map(_cleanTitleSentence)
        .firstWhere(
          (part) => part.split(' ').length >= 3,
          orElse: () => _cleanTitleSentence(cleaned),
        );

    final words = sentence
        .split(' ')
        .where((word) => word.trim().isNotEmpty)
        .take(7)
        .join(' ')
        .replaceAll(RegExp(r'[,.!?:;]+$'), '')
        .trim();

    if (words.isEmpty) return 'Новый чат';
    return _capitalizeTitle(words);
  }

  String _cleanTitleSentence(String text) {
    return text
        .replaceFirst(
          RegExp(
            r'^(конечно|хорошо|давай|отлично|смотри|я помогу|да)[,!.\s]+',
            caseSensitive: false,
          ),
          '',
        )
        .replaceFirst(
          RegExp(
            r'^(вот\s+)?(краткий|подробный)?\s*(ответ|решение|объяснение)[\s:.-]+',
            caseSensitive: false,
          ),
          '',
        )
        .trim();
  }

  String _capitalizeTitle(String text) {
    if (text.isEmpty) return text;
    return text[0].toUpperCase() + text.substring(1);
  }

  void reset() {
    state = const ChatState();
  }
}
