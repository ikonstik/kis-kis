import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../models/chat_message.dart';
import '../../models/chat_session.dart';
import '../../models/child.dart';
import '../../providers/app_providers.dart';
import '../../providers/experiment_version.dart';
import '../../services/chat_service.dart';
import '../../widgets/chat_bubble.dart';

class ChildHistoryScreen extends ConsumerStatefulWidget {
  const ChildHistoryScreen({super.key, required this.childId});

  final String childId;

  @override
  ConsumerState<ChildHistoryScreen> createState() => _ChildHistoryScreenState();
}

class _ChildHistoryScreenState extends ConsumerState<ChildHistoryScreen> {
  final _messagesScrollController = ScrollController();
  final _sessionScrollController = ScrollController();
  List<ChatSession> _sessions = [];
  ChatSession? _selectedSession;
  List<ChatMessage> _messages = [];
  bool _loadingSessions = true;
  bool _loadingMessages = false;
  String? _error;

  Child? _findChild(List<Child> children) {
    return children.where((c) => c.id == widget.childId).firstOrNull;
  }

  @override
  void initState() {
    super.initState();
    _loadSessions();
  }

  @override
  void dispose() {
    _messagesScrollController.dispose();
    _sessionScrollController.dispose();
    super.dispose();
  }

  void _scrollMessagesToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_messagesScrollController.hasClients) {
        _messagesScrollController.jumpTo(
          _messagesScrollController.position.maxScrollExtent,
        );
      }
    });
  }

  Future<void> _loadSessions() async {
    setState(() {
      _loadingSessions = true;
      _error = null;
    });
    try {
      final sessions = await ref
          .read(chatServiceProvider)
          .fetchSessions(widget.childId);
      setState(() {
        _sessions = sessions;
        _selectedSession = sessions.isNotEmpty ? sessions.first : null;
        _loadingSessions = false;
      });
      if (_selectedSession != null) {
        await _loadMessages(_selectedSession!.id);
      }
    } catch (e) {
      setState(() {
        _error = e.toString();
        _loadingSessions = false;
      });
    }
  }

  Future<void> _loadMessages(String sessionId) async {
    setState(() => _loadingMessages = true);
    try {
      final page = await ref
          .read(chatServiceProvider)
          .fetchMessages(sessionId, widget.childId);
      setState(() {
        _messages = page.messages;
        _loadingMessages = false;
      });
      _scrollMessagesToBottom();
    } catch (e) {
      setState(() {
        _error = e.toString();
        _loadingMessages = false;
      });
    }
  }

  void _openAssignmentComposer() {
    final session = _selectedSession;
    if (session == null) return;
    context.push(
      '/parent/children/${widget.childId}/assignments/new',
      extra: {
        'sessionId': session.id,
        'sessionTitle': session.title,
      },
    );
  }

  void _showSummarySheet() {
    final summary = _selectedSession?.parentSummary?.trim();
    final safetyNotes = _selectedSession?.safetyNotes?.trim();
    final hasSummary = summary != null && summary.isNotEmpty;
    final hasSafetyNotes = safetyNotes != null && safetyNotes.isNotEmpty;
    final sessionTitle = _selectedSession?.title ?? 'Чат';

    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (context) {
        return SafeArea(
          child: Padding(
            padding: EdgeInsets.only(
              left: 16,
              right: 16,
              top: 8,
              bottom: MediaQuery.of(context).viewInsets.bottom + 16,
            ),
            child: ConstrainedBox(
              constraints: BoxConstraints(
                maxHeight: MediaQuery.of(context).size.height * 0.7,
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    'Короткая сводка',
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                  const SizedBox(height: 4),
                  Text(
                    sessionTitle,
                    style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                      color: Theme.of(context).colorScheme.onSurfaceVariant,
                    ),
                  ),
                  const SizedBox(height: 16),
                  Flexible(
                    child: SingleChildScrollView(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          if (hasSummary)
                            Text(summary)
                          else
                            Text(
                              'Сводка по этому чату пока не сформирована.',
                              style: Theme.of(context).textTheme.bodyMedium
                                  ?.copyWith(
                                    color: Theme.of(
                                      context,
                                    ).colorScheme.onSurfaceVariant,
                                  ),
                            ),
                          if (hasSafetyNotes) ...[
                            const SizedBox(height: 16),
                            Text(
                              'Заметки о безопасности',
                              style: Theme.of(context).textTheme.titleSmall
                                  ?.copyWith(
                                    color: Theme.of(context).colorScheme.error,
                                  ),
                            ),
                            const SizedBox(height: 6),
                            Text(
                              safetyNotes,
                              style: TextStyle(
                                color: Theme.of(context).colorScheme.error,
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }

  Widget _buildMessagesPanel(BuildContext context) {
    if (_loadingMessages) {
      return const Center(child: CircularProgressIndicator());
    }

    if (_messages.isEmpty) {
      return Center(
        child: Text(
          _selectedSession == null ? 'Чатов пока нет' : 'Сообщений пока нет',
          style: Theme.of(context).textTheme.bodyMedium?.copyWith(
            color: Theme.of(context).colorScheme.onSurfaceVariant,
          ),
        ),
      );
    }

    return Scrollbar(
      controller: _messagesScrollController,
      thumbVisibility: true,
      child: ListView.separated(
        controller: _messagesScrollController,
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
        itemCount: _messages.length,
        separatorBuilder: (_, _) => const SizedBox(height: 12),
        itemBuilder: (context, index) {
          return ChatBubble(message: _messages[index]);
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final version = ref.watch(experimentVersionProvider);
    final childrenAsync = ref.watch(childrenProvider);
    final childName = childrenAsync.maybeWhen(
      data: (children) => _findChild(children)?.name ?? 'Ребёнок',
      orElse: () => 'Ребёнок',
    );

    return Scaffold(
      appBar: AppBar(title: Text('История · $childName')),
      body: _loadingSessions
          ? const Center(child: CircularProgressIndicator())
          : Column(
              children: [
                if (_sessions.isNotEmpty)
                  SizedBox(
                    height: 58,
                    child: Scrollbar(
                      controller: _sessionScrollController,
                      thumbVisibility: _sessions.length > 3,
                      child: ListView.separated(
                        controller: _sessionScrollController,
                        scrollDirection: Axis.horizontal,
                        primary: false,
                        padding: const EdgeInsets.fromLTRB(12, 8, 12, 10),
                        itemCount: _sessions.length,
                        separatorBuilder: (_, _) => const SizedBox(width: 8),
                        itemBuilder: (context, index) {
                          final session = _sessions[index];
                          final selected = _selectedSession?.id == session.id;
                          return ConstrainedBox(
                            constraints: const BoxConstraints(maxWidth: 220),
                            child: ChoiceChip(
                              label: Text(
                                session.title,
                                overflow: TextOverflow.ellipsis,
                              ),
                              selected: selected,
                              onSelected: (_) {
                                setState(() => _selectedSession = session);
                                _loadMessages(session.id);
                              },
                            ),
                          );
                        },
                      ),
                    ),
                  ),
                if (_error != null)
                  Padding(
                    padding: const EdgeInsets.all(12),
                    child: Text(
                      _error!,
                      style: const TextStyle(color: Colors.red),
                    ),
                  ),
                Expanded(child: _buildMessagesPanel(context)),
                if (!version.isExperiment) const Divider(height: 1),
                if (!version.isExperiment) Padding(
                  padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
                  child: SafeArea(
                    top: false,
                    child: Column(
                      children: [
                        SizedBox(
                          width: double.infinity,
                          child: FilledButton.icon(
                            onPressed: _selectedSession == null
                                ? null
                                : _openAssignmentComposer,
                            icon: const Icon(Icons.task_alt),
                            label: const Text('Выдать задание'),
                          ),
                        ),
                        const SizedBox(height: 8),
                        SizedBox(
                          width: double.infinity,
                          child: OutlinedButton.icon(
                            onPressed: _selectedSession == null
                                ? null
                                : _showSummarySheet,
                            icon: const Icon(Icons.summarize_outlined),
                            label: const Text('Посмотреть короткую сводку'),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
    );
  }
}
