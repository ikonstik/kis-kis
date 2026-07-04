import 'package:flutter/material.dart';
import 'package:flutter_markdown/flutter_markdown.dart';
import 'package:intl/intl.dart';

import '../models/chat_message.dart';

class ChatBubble extends StatelessWidget {
  const ChatBubble({
    super.key,
    required this.message,
  });

  final ChatMessage message;

  @override
  Widget build(BuildContext context) {
    final isUser = message.role == MessageRole.user;
    final time = DateFormat('HH:mm').format(message.createdAt.toLocal());
    final colors = Theme.of(context).colorScheme;

    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: BoxConstraints(
          maxWidth: MediaQuery.sizeOf(context).width * 0.78,
        ),
        child: Column(
          crossAxisAlignment:
              isUser ? CrossAxisAlignment.end : CrossAxisAlignment.start,
          children: [
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              decoration: BoxDecoration(
                color: isUser
                    ? colors.primary
                    : Colors.white.withValues(alpha: 0.88),
                borderRadius: BorderRadius.only(
                  topLeft: const Radius.circular(18),
                  topRight: const Radius.circular(18),
                  bottomLeft: Radius.circular(isUser ? 18 : 4),
                  bottomRight: Radius.circular(isUser ? 4 : 18),
                ),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 0.05),
                    blurRadius: 8,
                    offset: const Offset(0, 2),
                  ),
                ],
              ),
              child: isUser
                  ? Text(
                      message.content,
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 15,
                        height: 1.4,
                      ),
                    )
                  : _AssistantContent(
                      content: message.content,
                      isStreaming: message.isStreaming,
                    ),
            ),
            const SizedBox(height: 4),
            Text(
              message.isStreaming ? 'печатает...' : time,
              style: TextStyle(
                fontSize: 11,
                color: Colors.grey.shade600,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _AssistantContent extends StatelessWidget {
  const _AssistantContent({
    required this.content,
    required this.isStreaming,
  });

  final String content;
  final bool isStreaming;

  @override
  Widget build(BuildContext context) {
    if (content.isEmpty && isStreaming) {
      return const SizedBox(
        width: 24,
        height: 18,
        child: Align(
          alignment: Alignment.centerLeft,
          child: Text('...', style: TextStyle(color: Color(0xFF2D2A4A))),
        ),
      );
    }

    return MarkdownBody(
      data: content,
      shrinkWrap: true,
      selectable: true,
      styleSheet: MarkdownStyleSheet(
        p: const TextStyle(
          color: Color(0xFF2D2A4A),
          fontSize: 15,
          height: 1.4,
        ),
        h1: const TextStyle(
          color: Color(0xFF2D2A4A),
          fontSize: 20,
          fontWeight: FontWeight.bold,
        ),
        h2: const TextStyle(
          color: Color(0xFF2D2A4A),
          fontSize: 18,
          fontWeight: FontWeight.bold,
        ),
        h3: const TextStyle(
          color: Color(0xFF2D2A4A),
          fontSize: 16,
          fontWeight: FontWeight.w600,
        ),
        listBullet: const TextStyle(
          color: Color(0xFF2D2A4A),
          fontSize: 15,
        ),
        code: TextStyle(
          color: const Color(0xFF2D2A4A),
          fontSize: 14,
          backgroundColor: Colors.grey.shade200,
          fontFamily: 'monospace',
        ),
        codeblockDecoration: BoxDecoration(
          color: Colors.grey.shade100,
          borderRadius: BorderRadius.circular(8),
        ),
        blockquote: const TextStyle(
          color: Color(0xFF5C5878),
          fontSize: 15,
          fontStyle: FontStyle.italic,
        ),
        blockquoteDecoration: BoxDecoration(
          border: Border(
            left: BorderSide(
              color: Colors.grey.shade400,
              width: 3,
            ),
          ),
        ),
        a: TextStyle(
          color: Theme.of(context).colorScheme.primary,
          decoration: TextDecoration.underline,
        ),
      ),
    );
  }
}
