import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../models/api_exception.dart';
import '../../models/assignment.dart';
import '../../services/parent_service.dart';
import '../../theme/app_colors.dart';

enum _ComposeMode { choose, auto, manual, review }

class CreateAssignmentScreen extends ConsumerStatefulWidget {
  const CreateAssignmentScreen({
    super.key,
    required this.childId,
    required this.sessionId,
    required this.sessionTitle,
  });

  final String childId;
  final String sessionId;
  final String sessionTitle;

  @override
  ConsumerState<CreateAssignmentScreen> createState() =>
      _CreateAssignmentScreenState();
}

class _CreateAssignmentScreenState
    extends ConsumerState<CreateAssignmentScreen> {
  static const _needed = 3;

  final _promptController = TextEditingController();
  final _answerController = TextEditingController();
  _ComposeMode _mode = _ComposeMode.choose;
  final List<AssignmentDraft> _selected = [];
  final List<AssignmentDraft> _rejected = [];
  List<AssignmentDraft> _candidates = [];
  int _candidateIndex = 0;
  String _title = '';
  bool _loading = false;
  bool _sending = false;
  String? _error;

  @override
  void dispose() {
    _promptController.dispose();
    _answerController.dispose();
    super.dispose();
  }

  AssignmentDraft? get _currentCandidate {
    if (_candidateIndex < 0 || _candidateIndex >= _candidates.length) {
      return null;
    }
    return _candidates[_candidateIndex];
  }

  Future<void> _loadCandidates() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final batch = await ref
          .read(parentServiceProvider)
          .suggestAssignmentTasks(
            childId: widget.childId,
            sourceSessionId: widget.sessionId,
            rejected: _rejected,
            accepted: _selected,
          );
      if (!mounted) return;
      setState(() {
        _title = batch.title;
        _candidates = batch.candidates;
        _candidateIndex = 0;
        _mode = _ComposeMode.auto;
        _loading = false;
      });
    } on ApiException catch (e) {
      if (mounted) {
        setState(() {
          _error = e.message;
          _loading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e.toString();
          _loading = false;
        });
      }
    }
  }

  void _goAuto() {
    if (_selected.length >= _needed) {
      setState(() => _mode = _ComposeMode.review);
      return;
    }
    if (_currentCandidate != null) {
      setState(() => _mode = _ComposeMode.auto);
      return;
    }
    _loadCandidates();
  }

  void _goManual() {
    if (_selected.length >= _needed) {
      setState(() => _mode = _ComposeMode.review);
      return;
    }
    setState(() {
      _mode = _ComposeMode.manual;
      _error = null;
    });
  }

  void _addDraft(AssignmentDraft draft) {
    setState(() {
      _selected.add(draft);
      _error = null;
      _promptController.clear();
      _answerController.clear();
      if (_selected.length >= _needed) {
        _mode = _ComposeMode.review;
      }
    });
  }

  void _addCurrentCandidate() {
    final current = _currentCandidate;
    if (current == null) return;
    _addDraft(current);
    if (_selected.length < _needed) {
      _advanceOrReload();
    }
  }

  void _skipCurrentCandidate() {
    final current = _currentCandidate;
    if (current == null) return;
    _rejected.add(current);
    _advanceOrReload();
  }

  void _advanceOrReload() {
    final next = _candidateIndex + 1;
    if (next < _candidates.length) {
      setState(() => _candidateIndex = next);
      return;
    }
    _candidates = [];
    _candidateIndex = 0;
    _loadCandidates();
  }

  void _addManual() {
    final prompt = _promptController.text.trim();
    final answer = _answerController.text.trim();
    if (prompt.isEmpty || answer.isEmpty) {
      setState(() => _error = 'Нужны и условие, и ответ');
      return;
    }
    _addDraft(AssignmentDraft(prompt: prompt, answer: answer));
  }

  void _removeSelected(int index) {
    setState(() {
      _selected.removeAt(index);
      _mode = _ComposeMode.choose;
    });
  }

  Future<void> _send() async {
    if (_selected.length != _needed) return;
    setState(() {
      _sending = true;
      _error = null;
    });
    try {
      await ref
          .read(parentServiceProvider)
          .createAssignment(
            childId: widget.childId,
            sourceSessionId: widget.sessionId,
            title: _title.isEmpty ? null : _title,
            tasks: List<AssignmentDraft>.from(_selected),
          );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Задания отправлены ребёнку в отдельный чат'),
        ),
      );
      context.pop();
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Новые задания')),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                widget.sessionTitle,
                style: Theme.of(context).textTheme.titleMedium,
              ),
              const SizedBox(height: 4),
              Text(
                'Нужно набрать $_needed задания. Сейчас: ${_selected.length}.',
                style: const TextStyle(color: AppColors.cocoaMuted),
              ),
              const SizedBox(height: 16),
              if (_error != null) ...[
                Text(_error!, style: const TextStyle(color: Colors.red)),
                const SizedBox(height: 12),
              ],
              Expanded(child: _buildBody()),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildBody() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator());
    }
    return switch (_mode) {
      _ComposeMode.choose => _buildChoose(),
      _ComposeMode.auto => _buildAuto(),
      _ComposeMode.manual => _buildManual(),
      _ComposeMode.review => _buildReview(),
    };
  }

  Widget _buildChoose() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text(
          'Как добавить следующее задание?',
          style: TextStyle(fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 16),
        FilledButton.icon(
          onPressed: _goAuto,
          icon: const Icon(Icons.auto_awesome),
          label: const Text('Сформировать автоматически'),
        ),
        const SizedBox(height: 12),
        OutlinedButton.icon(
          onPressed: _goManual,
          icon: const Icon(Icons.edit_outlined),
          label: const Text('Задать самостоятельно'),
        ),
        if (_selected.isNotEmpty) ...[
          const SizedBox(height: 24),
          const Text('Уже добавлено', style: TextStyle(color: AppColors.cocoaMuted)),
          const SizedBox(height: 8),
          ..._selected.asMap().entries.map(
            (entry) => ListTile(
              contentPadding: EdgeInsets.zero,
              title: Text('Задание ${entry.key + 1}'),
              subtitle: Text(
                entry.value.prompt,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
              ),
              trailing: IconButton(
                onPressed: () => _removeSelected(entry.key),
                icon: const Icon(Icons.close),
              ),
            ),
          ),
        ],
      ],
    );
  }

  Widget _buildSwitchRow({required bool isAuto}) {
    return TextButton(
      onPressed: isAuto ? _goManual : _goAuto,
      child: Text(
        isAuto ? 'Задать это задание вручную' : 'Сформировать автоматически',
      ),
    );
  }

  Widget _buildAuto() {
    final current = _currentCandidate;
    if (current == null) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text('Больше вариантов нет, запросим ещё.'),
          const SizedBox(height: 16),
          FilledButton(onPressed: _loadCandidates, child: const Text('Ещё 5 заданий')),
          _buildSwitchRow(isAuto: true),
        ],
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          'Вариант ${_candidateIndex + 1} из ${_candidates.length}',
          style: const TextStyle(color: AppColors.cocoaMuted),
        ),
        const SizedBox(height: 12),
        Expanded(
          flex: 2,
          child: _ReadBlock(label: 'Задание', text: current.prompt),
        ),
        const SizedBox(height: 12),
        Expanded(
          flex: 1,
          child: _ReadBlock(label: 'Ответ', text: current.answer),
        ),
        const SizedBox(height: 16),
        FilledButton(
          onPressed: _addCurrentCandidate,
          child: const Text('Добавить это задание'),
        ),
        const SizedBox(height: 8),
        OutlinedButton(
          onPressed: _skipCurrentCandidate,
          child: const Text('Следующее'),
        ),
        _buildSwitchRow(isAuto: true),
      ],
    );
  }

  Widget _buildManual() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          flex: 2,
          child: TextField(
            controller: _promptController,
            maxLines: null,
            expands: true,
            textAlignVertical: TextAlignVertical.top,
            decoration: const InputDecoration(
              labelText: 'Введите текст задания',
              alignLabelWithHint: true,
            ),
          ),
        ),
        const SizedBox(height: 12),
        Expanded(
          flex: 1,
          child: TextField(
            controller: _answerController,
            maxLines: null,
            expands: true,
            textAlignVertical: TextAlignVertical.top,
            decoration: const InputDecoration(
              labelText: 'Введите эталон ответа',
              hintText:
                  'Правильный результат или ход. Ребёнок может написать это своими словами.',
              alignLabelWithHint: true,
            ),
          ),
        ),
        const SizedBox(height: 16),
        FilledButton(
          onPressed: _addManual,
          child: const Text('Добавить это задание'),
        ),
        _buildSwitchRow(isAuto: false),
      ],
    );
  }

  Widget _buildReview() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: ListView.separated(
            itemCount: _selected.length,
            separatorBuilder: (_, _) => const SizedBox(height: 12),
            itemBuilder: (context, index) {
              final item = _selected[index];
              return Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Text(
                            'Задание ${index + 1}',
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                          const Spacer(),
                          TextButton(
                            onPressed: () => _removeSelected(index),
                            child: const Text('Убрать'),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text(item.prompt),
                      const SizedBox(height: 12),
                      const Text(
                        'Ответ',
                        style: TextStyle(color: AppColors.cocoaMuted),
                      ),
                      const SizedBox(height: 4),
                      Text(item.answer),
                    ],
                  ),
                ),
              );
            },
          ),
        ),
        const SizedBox(height: 16),
        FilledButton(
          onPressed: _sending ? null : _send,
          child: Text(
            _sending ? 'Отправка...' : 'Отправить задания ребёнку',
          ),
        ),
      ],
    );
  }
}

class _ReadBlock extends StatelessWidget {
  const _ReadBlock({required this.label, required this.text});

  final String label;
  final String text;

  @override
  Widget build(BuildContext context) {
    return DecoratedBox(
      decoration: BoxDecoration(
        color: AppColors.ivory,
        borderRadius: BorderRadius.circular(18),
        border: const Border.fromBorderSide(BorderSide(color: AppColors.outline)),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: const TextStyle(color: AppColors.cocoaMuted)),
            const SizedBox(height: 8),
            Expanded(
              child: SingleChildScrollView(
                child: Text(text, style: const TextStyle(height: 1.4)),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
