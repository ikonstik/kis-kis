import 'package:flutter/material.dart';
import 'package:flutter_math_fork/flutter_math.dart';

import '../models/chat_message.dart';
import '../theme/app_colors.dart';
import '../utils/message_timestamp.dart';
import 'assistant_message_content.dart';

class ChatBubble extends StatefulWidget {
  ChatBubble({required this.message}) : super(key: ValueKey(message.id));

  final ChatMessage message;

  @override
  State<ChatBubble> createState() => _ChatBubbleState();
}

class _ChatBubbleState extends State<ChatBubble>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  late final Animation<double> _appear;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 320),
    );
    _appear = CurvedAnimation(parent: _controller, curve: Curves.easeOutCubic);
    _controller.forward();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final message = widget.message;
    final isUser = message.role == MessageRole.user;
    final timestamp = formatMessageTimestamp(message.createdAt);
    final colors = Theme.of(context).colorScheme;

    return FadeTransition(
      opacity: _appear,
      child: SlideTransition(
        position: Tween<Offset>(
          begin: Offset(isUser ? 0.06 : -0.06, 0.04),
          end: Offset.zero,
        ).animate(_appear),
        child: Align(
          alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
          child: ConstrainedBox(
            constraints: BoxConstraints(
              maxWidth: MediaQuery.sizeOf(context).width * 0.78,
            ),
            child: Column(
              crossAxisAlignment: isUser
                  ? CrossAxisAlignment.end
                  : CrossAxisAlignment.start,
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 14,
                    vertical: 10,
                  ),
                  decoration: BoxDecoration(
                    color: isUser ? colors.primary : AppColors.ivory,
                    borderRadius: BorderRadius.only(
                      topLeft: const Radius.circular(20),
                      topRight: const Radius.circular(20),
                      bottomLeft: Radius.circular(isUser ? 20 : 6),
                      bottomRight: Radius.circular(isUser ? 6 : 20),
                    ),
                    border: isUser
                        ? null
                        : Border.all(color: AppColors.outline),
                  ),
                  child: isUser
                      ? _UserMessageContent(content: message.content)
                      : AssistantMessageContent(
                          content: message.content,
                          isStreaming: message.isStreaming,
                        ),
                ),
                const SizedBox(height: 4),
                Text(
                  message.isStreaming ? 'печатает...' : timestamp,
                  style: const TextStyle(
                    fontSize: 11,
                    color: AppColors.cocoaMuted,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _UserMessageContent extends StatelessWidget {
  const _UserMessageContent({required this.content});

  final String content;

  static final _formula = RegExp(r'^\$(.+)\$', dotAll: true);

  @override
  Widget build(BuildContext context) {
    const style = TextStyle(color: Colors.white, fontSize: 15, height: 1.4);
    final formula = _formula.firstMatch(content);
    if (formula == null) {
      return Text(content, style: style);
    }
    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Math.tex(
        formula.group(1)!,
        textStyle: style,
        onErrorFallback: (_) => Text(content, style: style),
      ),
    );
  }
}
