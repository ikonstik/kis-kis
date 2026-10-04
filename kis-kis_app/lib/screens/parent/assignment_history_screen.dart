import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../models/assignment.dart';
import '../../models/chat_message.dart';
import '../../services/chat_service.dart';
import '../../services/parent_service.dart';
import '../../widgets/chat_bubble.dart';

class AssignmentHistoryScreen extends ConsumerStatefulWidget {
  const AssignmentHistoryScreen({
    super.key,
    required this.childId,
    required this.assignmentId,
  });

  final String childId;
  final String assignmentId;

  @override
  ConsumerState<AssignmentHistoryScreen> createState() =>
      _AssignmentHistoryScreenState();
}

class _AssignmentHistoryScreenState
    extends ConsumerState<AssignmentHistoryScreen> {
  Assignment? _assignment;
  List<ChatMessage> _messages = const [];
  bool _isLoading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    Future.microtask(_load);
  }

  Future<void> _load() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final assignments = await ref
          .read(parentServiceProvider)
          .fetchAssignments(widget.childId);
      final assignment = assignments.assignments
          .where((item) => item.id == widget.assignmentId)
          .firstOrNull;
      if (assignment == null) {
        throw StateError('Задание не найдено');
      }

      final messages = await _loadAllMessages(
        ref.read(chatServiceProvider),
        assignment.chatSessionId,
      );
      if (!mounted) return;
      setState(() {
        _assignment = assignment;
        _messages = messages;
        _isLoading = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.toString();
        _isLoading = false;
      });
    }
  }

  Future<List<ChatMessage>> _loadAllMessages(
    ChatService service,
    String sessionId,
  ) async {
    var messages = <ChatMessage>[];
    String? beforeId;
    do {
      final page = await service.fetchMessages(
        sessionId,
        widget.childId,
        limit: 100,
        beforeId: beforeId,
      );
      messages = [...page.messages, ...messages];
      beforeId = page.hasMore ? page.nextBeforeId : null;
    } while (beforeId != null);
    return messages;
  }

  @override
  Widget build(BuildContext context) {
    final assignment = _assignment;
    return Scaffold(
      appBar: AppBar(title: const Text('Выполнение задания')),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
          ? _ErrorState(message: _error!, onRetry: _load)
          : RefreshIndicator(
              onRefresh: _load,
              child: ListView(
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.all(16),
                children: [
                  _AssignmentSummary(assignment: assignment!),
                  const SizedBox(height: 12),
                  Text('Задачи', style: Theme.of(context).textTheme.titleLarge),
                  const SizedBox(height: 8),
                  ...assignment.tasks.map(
                    (task) => Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: _TaskCard(task: task),
                    ),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    'История выполнения',
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                  const SizedBox(height: 8),
                  if (_messages.isEmpty)
                    const Card(
                      child: Padding(
                        padding: EdgeInsets.all(16),
                        child: Text('Ответов пока нет'),
                      ),
                    )
                  else
                    ..._messages.map(
                      (message) => Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: ChatBubble(message: message),
                      ),
                    ),
                ],
              ),
            ),
    );
  }
}

class _AssignmentSummary extends StatelessWidget {
  const _AssignmentSummary({required this.assignment});

  final Assignment assignment;

  @override
  Widget build(BuildContext context) {
    final skipped = assignment.tasks.where((task) => task.isSkipped).length;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              assignment.title,
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 8),
            Text(
              assignment.isCompleted
                  ? 'Выполнено'
                  : 'В работе · задача ${_currentPosition(assignment)} из ${assignment.tasksTotal}',
            ),
            const SizedBox(height: 6),
            Text(
              'Верно: ${assignment.tasksCorrect} · '
              'Пропущено: $skipped · '
              'Звёзды: ${assignment.starsAwarded} из ${assignment.starsPossible} ★',
            ),
            if (assignment.parentInstructions?.trim().isNotEmpty == true) ...[
              const SizedBox(height: 12),
              Text(
                'Требования родителя',
                style: Theme.of(context).textTheme.titleSmall,
              ),
              const SizedBox(height: 4),
              Text(assignment.parentInstructions!.trim()),
            ],
          ],
        ),
      ),
    );
  }

  int _currentPosition(Assignment assignment) {
    return assignment.tasks
            .where((task) => !task.isCorrect && !task.isSkipped)
            .firstOrNull
            ?.position ??
        assignment.tasksTotal;
  }
}

class _TaskCard extends StatelessWidget {
  const _TaskCard({required this.task});

  final AssignmentTask task;

  @override
  Widget build(BuildContext context) {
    final (label, icon, color) = switch (task.status) {
      'correct' => (
        'Верно',
        Icons.check_circle_rounded,
        const Color(0xFF5B8A4A),
      ),
      'skipped' => (
        'Пропущено',
        Icons.skip_next_rounded,
        const Color(0xFFD4784A),
      ),
      _ => (
        'В работе',
        Icons.pending_rounded,
        Theme.of(context).colorScheme.primary,
      ),
    };
    return Card(
      child: ExpansionTile(
        leading: Icon(icon, color: color),
        title: Text('Задача ${task.position} · $label'),
        subtitle: Text(
          '${task.attempts} ${_attemptWord(task.attempts)} · ${task.stars} ★',
        ),
        childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        expandedCrossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(task.prompt),
          if (task.childAnswer?.trim().isNotEmpty == true) ...[
            const SizedBox(height: 12),
            Text(
              'Последний ответ',
              style: Theme.of(context).textTheme.titleSmall,
            ),
            Text(task.childAnswer!.trim()),
          ],
          if (task.feedback?.trim().isNotEmpty == true) ...[
            const SizedBox(height: 12),
            Text(
              'Обратная связь',
              style: Theme.of(context).textTheme.titleSmall,
            ),
            Text(task.feedback!.trim()),
          ],
        ],
      ),
    );
  }

  String _attemptWord(int count) {
    if (count % 10 == 1 && count % 100 != 11) return 'ошибка';
    if ({2, 3, 4}.contains(count % 10) &&
        !(12 <= count % 100 && count % 100 <= 14)) {
      return 'ошибки';
    }
    return 'ошибок';
  }
}

class _ErrorState extends StatelessWidget {
  const _ErrorState({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(message, textAlign: TextAlign.center),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh),
              label: const Text('Повторить'),
            ),
          ],
        ),
      ),
    );
  }
}
