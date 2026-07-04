enum MessageRole { user, assistant }

class ChatMessage {
  const ChatMessage({
    required this.id,
    required this.chatSessionId,
    required this.content,
    required this.role,
    this.modelUsed,
    this.tokensUsed,
    required this.createdAt,
    this.isStreaming = false,
  });

  factory ChatMessage.fromJson(Map<String, dynamic> json) {
    return ChatMessage(
      id: json['id'] as String,
      chatSessionId: json['chat_session_id'] as String,
      content: json['content'] as String,
      role: json['role'] == 'assistant'
          ? MessageRole.assistant
          : MessageRole.user,
      modelUsed: json['model_used'] as String?,
      tokensUsed: json['tokens_used'] as int?,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  ChatMessage copyWith({
    String? id,
    String? chatSessionId,
    String? content,
    MessageRole? role,
    String? modelUsed,
    int? tokensUsed,
    DateTime? createdAt,
    bool? isStreaming,
  }) {
    return ChatMessage(
      id: id ?? this.id,
      chatSessionId: chatSessionId ?? this.chatSessionId,
      content: content ?? this.content,
      role: role ?? this.role,
      modelUsed: modelUsed ?? this.modelUsed,
      tokensUsed: tokensUsed ?? this.tokensUsed,
      createdAt: createdAt ?? this.createdAt,
      isStreaming: isStreaming ?? this.isStreaming,
    );
  }

  final String id;
  final String chatSessionId;
  final String content;
  final MessageRole role;
  final String? modelUsed;
  final int? tokensUsed;
  final DateTime createdAt;
  final bool isStreaming;
}

class ChatReply {
  const ChatReply({
    required this.reply,
    required this.modelUsed,
    required this.sessionId,
    this.tokensUsed,
    this.processingTimeMs,
  });

  factory ChatReply.fromJson(Map<String, dynamic> json) {
    return ChatReply(
      reply: json['reply'] as String,
      modelUsed: json['model_used'] as String,
      sessionId: json['session_id'] as String,
      tokensUsed: json['tokens_used'] as int?,
      processingTimeMs: json['processing_time_ms'] as int?,
    );
  }

  final String reply;
  final String modelUsed;
  final String sessionId;
  final int? tokensUsed;
  final int? processingTimeMs;
}

class MessagePage {
  const MessagePage({
    required this.messages,
    required this.total,
    required this.sessionId,
    required this.sessionTitle,
    required this.limit,
    required this.hasMore,
    this.nextBeforeId,
  });

  factory MessagePage.fromJson(Map<String, dynamic> json) {
    return MessagePage(
      messages: (json['messages'] as List<dynamic>)
          .map((e) => ChatMessage.fromJson(e as Map<String, dynamic>))
          .toList(),
      total: json['total'] as int,
      sessionId: json['session_id'] as String,
      sessionTitle: json['session_title'] as String,
      limit: json['limit'] as int,
      hasMore: json['has_more'] as bool? ?? false,
      nextBeforeId: json['next_before_id'] as String?,
    );
  }

  final List<ChatMessage> messages;
  final int total;
  final String sessionId;
  final String sessionTitle;
  final int limit;
  final bool hasMore;
  final String? nextBeforeId;
}
