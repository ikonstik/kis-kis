import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:math_keyboard/math_keyboard.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../legal/consent_texts.dart';
import '../../models/chat_message.dart';
import '../../models/chat_session.dart';
import '../../providers/app_providers.dart';
import '../../providers/chat_provider.dart';
import '../../services/child_session_service.dart';
import '../../widgets/cat_avatar.dart';
import '../../widgets/chat_bubble.dart';

class ChildChatScreen extends ConsumerStatefulWidget {
  const ChildChatScreen({super.key});

  @override
  ConsumerState<ChildChatScreen> createState() => _ChildChatScreenState();
}

class _ChildChatScreenState extends ConsumerState<ChildChatScreen> {
  final _messageController = TextEditingController();
  final _mathController = MathFieldEditingController();
  final _mathFocusNode = FocusNode();
  final _scrollController = ScrollController();
  bool _formulaMode = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      await ref.read(childSessionServiceProvider).syncChildProfile();
      ref.invalidate(childSessionProvider);
      ref.read(chatControllerProvider.notifier).loadActiveSession();
      await _showSafetyNoticeIfNeeded();
    });
  }

  @override
  void dispose() {
    _messageController.dispose();
    _mathController.dispose();
    _mathFocusNode.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 250),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _showSafetyNoticeIfNeeded() async {
    final session = await ref.read(childSessionServiceProvider).loadSession();
    final childId = session?.childId;
    if (childId == null || !mounted) return;
    final prefs = await SharedPreferences.getInstance();
    final key = 'safety_notice_seen_$childId';
    if (prefs.getBool(key) == true || !mounted) return;
    await showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (context) => AlertDialog(
        title: const Text('Важно'),
        content: const Text(ConsentTexts.childSafetyNotice),
        actions: [
          FilledButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Понятно'),
          ),
        ],
      ),
    );
    await prefs.setBool(key, true);
  }

  Future<void> _send() async {
    final text = _formulaMode
        ? _mathController.currentEditingValue(placeholderWhenEmpty: false)
        : _messageController.text;
    if (text.trim().isEmpty) return;
    if (_formulaMode) {
      _mathController.clear();
    } else {
      _messageController.clear();
    }
    final message = _formulaMode ? '\$$text\$' : text;
    await ref.read(chatControllerProvider.notifier).sendMessage(message);
    _scrollToBottom();
  }

  Future<void> _logout() async {
    ref.read(chatControllerProvider.notifier).reset();
    await ref.read(childSessionServiceProvider).clearSession();
    if (mounted) context.go('/');
  }

  @override
  Widget build(BuildContext context) {
    final chatState = ref.watch(chatControllerProvider);
    final sessionAsync = ref.watch(childSessionProvider);

    ref.listen(chatControllerProvider, (prev, next) {
      if (next.messages.length != (prev?.messages.length ?? 0)) {
        _scrollToBottom();
      }
    });

    final childName = sessionAsync.maybeWhen(
      data: (s) => s?.name ?? 'друг',
      orElse: () => 'друг',
    );
    final avatarType = sessionAsync.maybeWhen(
      data: (s) => s?.avatarType ?? 'cat',
      orElse: () => 'cat',
    );

    final stars = sessionAsync.maybeWhen(
      data: (s) => s?.starsEarned ?? 0,
      orElse: () => 0,
    );
    final isAssignment = chatState.sessionKind == 'assignment';
    final canSend =
        !chatState.isSending &&
        !chatState.isSkipping &&
        (!isAssignment || chatState.sessionId != null);
    final showSkip =
        isAssignment && chatState.canSkip && chatState.assignmentAttempts >= 3;

    return MathKeyboardTheme(
      decimalSeparator: DecimalSeparator.comma,
      child: MathKeyboardViewInsets(
        child: Scaffold(
      appBar: AppBar(
        title: Text('Привет, $childName!'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 8),
            child: Center(
              child: Text(
                '$stars ★',
                style: const TextStyle(fontWeight: FontWeight.w600),
              ),
            ),
          ),
          IconButton(
            onPressed: _logout,
            icon: const Icon(Icons.logout_rounded),
            tooltip: 'Выйти',
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 8, 12, 0),
            child: SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'chat', label: Text('Чаты')),
                ButtonSegment(value: 'assignment', label: Text('Задания')),
              ],
              selected: {chatState.sessionKind},
              onSelectionChanged: chatState.isSending || chatState.isSkipping
                  ? null
                  : (values) {
                      final kind = values.first;
                      ref
                          .read(chatControllerProvider.notifier)
                          .loadActiveSession(kind: kind);
                    },
            ),
          ),
          if (chatState.error != null)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
              child: Text(
                chatState.error!,
                style: const TextStyle(color: Colors.red),
                textAlign: TextAlign.center,
              ),
            ),
          if (chatState.sessions.isNotEmpty)
            _ChatSessionBar(
              sessions: chatState.sessions,
              selectedSessionId: chatState.sessionId,
              showNewChat: !isAssignment,
              onNewChat: chatState.isSending || isAssignment
                  ? null
                  : () {
                      ref.read(chatControllerProvider.notifier).startNewChat();
                      _scrollToBottom();
                    },
              onSelect: chatState.isSending || chatState.isSkipping
                  ? null
                  : (sessionId) async {
                      await ref
                          .read(chatControllerProvider.notifier)
                          .selectSession(sessionId);
                      _scrollToBottom();
                    },
            ),
          if (isAssignment &&
              !chatState.isLoading &&
              chatState.sessions.isEmpty)
            const Padding(
              padding: EdgeInsets.all(16),
              child: Text(
                'Пока нет заданий. Родитель может составить их из истории чата.',
                textAlign: TextAlign.center,
              ),
            ),
          Expanded(
            child: chatState.isLoading
                ? const Center(child: CircularProgressIndicator())
                : _ChatMessageArea(
                    messages: chatState.messages,
                    avatarState: chatState.avatarState,
                    avatarType: avatarType,
                    scrollController: _scrollController,
                    emptyHint: isAssignment
                        ? 'Выбери задание сверху и отвечай своими словами.'
                        : 'Спроси меня о домашке или школьной теме!',
                  ),
          ),
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (showSkip)
                    Align(
                      alignment: Alignment.centerLeft,
                      child: TextButton.icon(
                        onPressed: chatState.isSkipping || chatState.isSending
                            ? null
                            : () async {
                                await ref
                                    .read(chatControllerProvider.notifier)
                                    .skipCurrentTask();
                                _scrollToBottom();
                              },
                        icon: chatState.isSkipping
                            ? const SizedBox(
                                width: 14,
                                height: 14,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Icon(Icons.skip_next_rounded, size: 18),
                        label: const Text('Пропустить'),
                      ),
                    ),
                  AnimatedContainer(
                    duration: const Duration(milliseconds: 220),
                    curve: Curves.easeOutCubic,
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: Colors.white.withValues(alpha: 0.78),
                      borderRadius: BorderRadius.circular(24),
                      border: Border.all(
                        color: Theme.of(context).colorScheme.outline,
                      ),
                    ),
                    child: Row(
                      children: [
                        IconButton(
                          tooltip: _formulaMode
                              ? 'Писать текст'
                              : 'Набрать формулу',
                          onPressed:
                              chatState.isSending || chatState.isSkipping
                              ? null
                              : () {
                                  FocusScope.of(context).unfocus();
                                  setState(() => _formulaMode = !_formulaMode);
                                },
                          icon: Icon(
                            _formulaMode
                                ? Icons.notes_rounded
                                : Icons.functions_rounded,
                          ),
                        ),
                        Expanded(
                          child: _formulaMode
                              ? MathField(
                                  controller: _mathController,
                                  focusNode: _mathFocusNode,
                                  keyboardType: MathKeyboardType.expression,
                                  variables: const ['x', 'y', 'a', 'b', 'n'],
                                  decimalSeparator: DecimalSeparator.comma,
                                  decoration: const InputDecoration(
                                    filled: false,
                                    isDense: true,
                                    border: InputBorder.none,
                                    enabledBorder: InputBorder.none,
                                    focusedBorder: InputBorder.none,
                                    hintText: 'Набери формулу',
                                  ),
                                  onSubmitted: canSend ? (_) => _send() : null,
                                )
                              : TextField(
                                  controller: _messageController,
                                  enabled: canSend || chatState.isSending,
                                  keyboardType: TextInputType.multiline,
                                  textInputAction: TextInputAction.newline,
                                  minLines: 1,
                                  maxLines: 2,
                                  decoration: InputDecoration(
                                    filled: false,
                                    border: InputBorder.none,
                                    enabledBorder: InputBorder.none,
                                    focusedBorder: InputBorder.none,
                                    hintText: isAssignment
                                        ? 'Напиши ответ на задание'
                                        : 'С какой задачей тебе помочь?',
                                    suffixIcon:
                                        chatState.isSending ||
                                            chatState.isSkipping
                                        ? const Padding(
                                            padding: EdgeInsets.all(12),
                                            child: SizedBox(
                                              width: 18,
                                              height: 18,
                                              child: CircularProgressIndicator(
                                                strokeWidth: 2,
                                              ),
                                            ),
                                          )
                                        : null,
                                  ),
                                ),
                        ),
                        const SizedBox(width: 8),
                        if (chatState.isSending) ...[
                          IconButton.filledTonal(
                            onPressed: () {
                              ref
                                  .read(chatControllerProvider.notifier)
                                  .stopResponse();
                            },
                            icon: const Icon(Icons.stop_rounded),
                            tooltip: 'Остановить ответ',
                          ),
                          const SizedBox(width: 8),
                        ],
                        AnimatedScale(
                          scale: canSend ? 1 : 0.92,
                          duration: const Duration(milliseconds: 180),
                          child: Opacity(
                            opacity: canSend ? 1 : 0.35,
                            child: FloatingActionButton.small(
                              heroTag: 'send-message',
                              onPressed: canSend ? _send : null,
                              child: const Icon(Icons.send_rounded),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
        ),
      ),
    );
  }
}

class _ChatSessionBar extends StatefulWidget {
  const _ChatSessionBar({
    required this.sessions,
    required this.selectedSessionId,
    required this.onSelect,
    required this.onNewChat,
    this.showNewChat = true,
  });

  final List<ChatSession> sessions;
  final String? selectedSessionId;
  final ValueChanged<String>? onSelect;
  final VoidCallback? onNewChat;
  final bool showNewChat;

  @override
  State<_ChatSessionBar> createState() => _ChatSessionBarState();
}

class _ChatSessionBarState extends State<_ChatSessionBar> {
  final _scrollController = ScrollController();

  @override
  void dispose() {
    _scrollController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: 58,
      child: Scrollbar(
        controller: _scrollController,
        thumbVisibility: widget.sessions.length > 3,
        child: ListView.separated(
          controller: _scrollController,
          scrollDirection: Axis.horizontal,
          primary: false,
          padding: const EdgeInsets.fromLTRB(12, 8, 12, 10),
          itemCount: widget.sessions.length + (widget.showNewChat ? 1 : 0),
          separatorBuilder: (_, _) => const SizedBox(width: 8),
          itemBuilder: (context, index) {
            if (widget.showNewChat && index == 0) {
              return ActionChip(
                avatar: const Icon(Icons.add, size: 18),
                label: const Text('Новый'),
                onPressed: widget.onNewChat,
              );
            }

            final session =
                widget.sessions[widget.showNewChat ? index - 1 : index];
            return ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 220),
              child: ChoiceChip(
                label: Text(session.title, overflow: TextOverflow.ellipsis),
                selected: widget.selectedSessionId == session.id,
                onSelected: widget.onSelect == null
                    ? null
                    : (_) => widget.onSelect?.call(session.id),
              ),
            );
          },
        ),
      ),
    );
  }
}

class _ChatMessageArea extends StatelessWidget {
  const _ChatMessageArea({
    required this.messages,
    required this.avatarState,
    required this.avatarType,
    required this.scrollController,
    this.emptyHint = 'Спроси меня о домашке или школьной теме!',
  });

  final List<ChatMessage> messages;
  final AvatarState avatarState;
  final String avatarType;
  final ScrollController scrollController;
  final String emptyHint;

  @override
  Widget build(BuildContext context) {
    final hasMessages = messages.isNotEmpty;
    final colors = Theme.of(context).colorScheme;

    return Stack(
      fit: StackFit.expand,
      children: [
        AnimatedOpacity(
          duration: const Duration(milliseconds: 450),
          curve: Curves.easeOutCubic,
          opacity: hasMessages ? 0.55 : 1,
          child: CatAvatar(
            state: avatarState,
            avatarType: avatarType,
            expand: true,
            fit: hasMessages ? BoxFit.cover : BoxFit.contain,
          ),
        ),
        if (hasMessages)
          DecoratedBox(
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
                colors: [
                  colors.surface.withValues(alpha: 0.08),
                  colors.surface.withValues(alpha: 0.45),
                ],
              ),
            ),
          ),
        if (!hasMessages)
          Align(
            alignment: Alignment.bottomCenter,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(24, 0, 24, 32),
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: colors.surface.withValues(alpha: 0.92),
                  borderRadius: BorderRadius.circular(22),
                  border: Border.all(color: colors.outline),
                ),
                child: Padding(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 20,
                    vertical: 16,
                  ),
                  child: Text(
                    emptyHint,
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      color: colors.onSurface.withValues(alpha: 0.75),
                      height: 1.35,
                    ),
                  ),
                ),
              ),
            ),
          )
        else
          ListView.builder(
            controller: scrollController,
            padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
            itemCount: messages.length,
            itemBuilder: (context, index) {
              return Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: ChatBubble(message: messages[index]),
              );
            },
          ),
      ],
    );
  }
}
