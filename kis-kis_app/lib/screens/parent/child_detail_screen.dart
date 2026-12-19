import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../legal/consent_texts.dart';
import '../../models/assignment.dart';
import '../../models/child.dart';
import '../../providers/app_providers.dart';
import '../../providers/experiment_version.dart';
import '../../services/child_session_service.dart';
import '../../services/parent_service.dart';
import '../../widgets/consent_checkbox.dart';

class ChildDetailScreen extends ConsumerStatefulWidget {
  const ChildDetailScreen({super.key, required this.childId});

  final String childId;

  @override
  ConsumerState<ChildDetailScreen> createState() => _ChildDetailScreenState();
}

class _ChildDetailScreenState extends ConsumerState<ChildDetailScreen> {
  String? _token;
  bool _isLoadingToken = false;
  bool _isRevokingTokens = false;
  bool _isSavingSettings = false;
  String? _error;
  List<Assignment> _assignments = [];
  int _starsEarned = 0;
  bool _loadingAssignments = true;

  @override
  void initState() {
    super.initState();
    _loadAssignments();
  }

  Future<void> _loadAssignments() async {
    setState(() => _loadingAssignments = true);
    try {
      final list = await ref
          .read(parentServiceProvider)
          .fetchAssignments(widget.childId);
      if (!mounted) return;
      setState(() {
        _assignments = list.assignments;
        _starsEarned = list.starsEarned;
        _loadingAssignments = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.toString();
        _loadingAssignments = false;
      });
    }
  }

  Child? _findChild(List<Child> children) {
    return children.where((c) => c.id == widget.childId).firstOrNull;
  }

  Future<void> _issueToken(Child child) async {
    setState(() {
      _isLoadingToken = true;
      _error = null;
    });
    try {
      final token = await ref
          .read(childSessionServiceProvider)
          .issueTokenFromParent(child.id);
      setState(() => _token = token.accessToken);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      setState(() => _isLoadingToken = false);
    }
  }

  Future<void> _deleteChild() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Отозвать согласие и удалить профиль?'),
        content: const Text(
          'Это отзовёт согласие законного представителя. '
          'Профиль ребёнка, чаты, задания и журнал будут удалены.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Отмена'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Удалить', style: TextStyle(color: Colors.red)),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    await ref.read(childrenProvider.notifier).removeChild(widget.childId);
    if (mounted) context.pop();
  }

  Future<void> _revokeTokens(Child child) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Отозвать все токены?'),
        content: const Text(
          'Доступ к чату будет заблокирован на всех устройствах. '
          'Для повторного входа потребуется новый токен.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Отмена'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Отозвать'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    setState(() {
      _isRevokingTokens = true;
      _error = null;
    });
    try {
      await ref.read(parentServiceProvider).revokeChildTokens(child.id);
      if (!mounted) return;
      setState(() => _token = null);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Все токены ребёнка отозваны')),
      );
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _isRevokingTokens = false);
    }
  }

  Future<void> _showSettingsDialog(Child child) async {
    final version = ref.read(experimentVersionProvider);
    if (!version.showsPreferences) return;
    final instructionsController = TextEditingController(
      text: child.customInstructions ?? '',
    );
    var teachingProfile = child.teachingProfile;
    var safetyLevel = child.safetyLevel;

    final result =
        await showDialog<
          ({
            String teachingProfile,
            String safetyLevel,
            String customInstructions,
          })
        >(
          context: context,
          builder: (context) {
            return StatefulBuilder(
              builder: (context, setDialogState) => AlertDialog(
                title: const Text('Настройки ассистента'),
                content: SingleChildScrollView(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      DropdownButtonFormField<String>(
                        initialValue: teachingProfile,
                        decoration: const InputDecoration(
                          labelText: 'Стиль обучения',
                        ),
                        items: teachingProfiles
                            .map(
                              (profile) => DropdownMenuItem(
                                value: profile,
                                child: Text(
                                  teachingProfileLabels[profile] ?? profile,
                                ),
                              ),
                            )
                            .toList(),
                        onChanged: (value) {
                          if (value != null) {
                            setDialogState(() => teachingProfile = value);
                          }
                        },
                      ),
                      const SizedBox(height: 8),
                      Text(
                        teachingProfileDescriptions[teachingProfile] ?? '',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                      const SizedBox(height: 16),
                      if (!version.isExperiment) ...[
                        DropdownButtonFormField<String>(
                          initialValue: safetyLevel,
                          decoration: const InputDecoration(
                            labelText: 'Уровень безопасности',
                          ),
                          items: safetyLevels
                              .map(
                                (level) => DropdownMenuItem(
                                  value: level,
                                  child: Text(safetyLevelLabels[level] ?? level),
                                ),
                              )
                              .toList(),
                          onChanged: (value) {
                            if (value != null) {
                              setDialogState(() => safetyLevel = value);
                            }
                          },
                        ),
                        const SizedBox(height: 8),
                        Text(
                          safetyLevelDescriptions[safetyLevel] ?? '',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                        const SizedBox(height: 16),
                      ],
                      TextField(
                        controller: instructionsController,
                        minLines: 4,
                        maxLines: 7,
                        decoration: InputDecoration(
                          labelText: version.isExperiment
                              ? 'Учебные темы и тематические ограничения'
                              : 'Дополнительные инструкции',
                          hintText: version.isExperiment
                              ? 'Например: чаще приводить примеры из биологии; '
                                  'не обсуждать компьютерные игры'
                              : 'Например: чаще приводить примеры из биологии',
                          alignLabelWithHint: true,
                        ),
                      ),
                    ],
                  ),
                ),
                actions: [
                  TextButton(
                    onPressed: () => Navigator.pop(context),
                    child: const Text('Отмена'),
                  ),
                  FilledButton(
                    onPressed: () => Navigator.pop(context, (
                      teachingProfile: teachingProfile,
                      safetyLevel: safetyLevel,
                      customInstructions: instructionsController.text,
                    )),
                    child: const Text('Сохранить'),
                  ),
                ],
              ),
            );
          },
        );

    instructionsController.dispose();
    if (result == null || !mounted) return;

    setState(() {
      _isSavingSettings = true;
      _error = null;
    });
    try {
      await ref
          .read(childrenProvider.notifier)
          .updateChildSettings(
            childId: child.id,
            teachingProfile: result.teachingProfile,
            safetyLevel: result.safetyLevel,
            customInstructions: result.customInstructions,
          );
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _isSavingSettings = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final childrenAsync = ref.watch(childrenProvider);
    final version = ref.watch(experimentVersionProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Профиль ребёнка')),
      body: childrenAsync.when(
        data: (children) {
          final child = _findChild(children);
          if (child == null) {
            return const Center(child: Text('Ребёнок не найден'));
          }
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(20),
                  child: Row(
                    children: [
                      CircleAvatar(
                        radius: 30,
                        backgroundColor: const Color(0xFFF0C4A8),
                        child: Text(switch (child.avatarType) {
                          'fox' => '🦊',
                          'bear' => '🐻',
                          'owl' => '🦉',
                          'dog' => '🐶',
                          _ => '🐱',
                        }, style: const TextStyle(fontSize: 28)),
                      ),
                      const SizedBox(width: 16),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              child.name,
                              style: Theme.of(context).textTheme.headlineSmall,
                            ),
                            const SizedBox(height: 6),
                            Text('${child.avatarLabel} · ${child.gradeLabel}'),
                            const SizedBox(height: 6),
                            Text(
                              'Звёзды: ${!_loadingAssignments ? _starsEarned : child.starsEarned} ★',
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              if (version.isExperiment) ...[
                Card(
                  child: ListTile(
                    title: Text('Безопасность: ${child.safetyLevelLabel}'),
                    subtitle: Text(
                      safetyLevelDescriptions[child.safetyLevel] ?? '',
                    ),
                  ),
                ),
                const SizedBox(height: 12),
              ],
              if (version.showsPreferences) ...[
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Настройки ассистента',
                          style: Theme.of(context).textTheme.titleMedium,
                        ),
                        const SizedBox(height: 8),
                        Text('Стиль обучения: ${child.teachingProfileLabel}'),
                        if (!version.isExperiment) ...[
                          Text('Безопасность: ${child.safetyLevelLabel}'),
                          const SizedBox(height: 8),
                          Text(
                            safetyLevelDescriptions[child.safetyLevel] ?? '',
                            style: TextStyle(color: Colors.grey.shade700),
                          ),
                          const SizedBox(height: 8),
                        ],
                        if (child.customInstructions != null &&
                            child.customInstructions!.isNotEmpty)
                          Text(
                            child.customInstructions!,
                            style: TextStyle(color: Colors.grey.shade700),
                          )
                        else
                          Text(
                            'Дополнительные инструкции не заданы',
                            style: TextStyle(color: Colors.grey.shade600),
                          ),
                        const SizedBox(height: 12),
                        OutlinedButton.icon(
                          onPressed: _isSavingSettings
                              ? null
                              : () => _showSettingsDialog(child),
                          icon: const Icon(Icons.tune),
                          label: Text(
                            _isSavingSettings
                                ? 'Сохранение...'
                                : 'Изменить настройки',
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 12),
              ],
              if (!version.isExperiment) ...[
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Задания',
                          style: Theme.of(context).textTheme.titleMedium,
                        ),
                        const SizedBox(height: 8),
                        if (_loadingAssignments)
                          const Padding(
                            padding: EdgeInsets.symmetric(vertical: 12),
                            child: Center(child: CircularProgressIndicator()),
                          )
                        else if (_assignments.isEmpty)
                          Text(
                            'Пока нет заданий. Откройте историю чата и нажмите «Составить задания».',
                            style: TextStyle(color: Colors.grey.shade700),
                          )
                        else
                          ..._assignments.map(
                            (item) => ListTile(
                              contentPadding: EdgeInsets.zero,
                              title: Text(item.title),
                              subtitle: Text(
                                item.isCompleted
                                    ? 'Выполнено · ${item.progressLabel} · ${item.starsAwarded} ★'
                                    : 'В работе · ${item.progressLabel} · ${item.starsAwarded} из ${item.starsPossible} ★',
                              ),
                              trailing: const Icon(Icons.chevron_right),
                              onTap: () => context.push(
                                '/parent/children/${widget.childId}/assignments/${item.id}',
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 12),
              ],
              if (version.showsHistory) ...[
                ElevatedButton.icon(
                  onPressed: () =>
                      context.push('/parent/children/${child.id}/history'),
                  icon: const Icon(Icons.history),
                  label: const Text('История сообщений'),
                ),
                const SizedBox(height: 12),
              ],
              Card(
                child: SwitchListTile(
                  contentPadding: const EdgeInsets.symmetric(horizontal: 16),
                  title: InkWell(
                    onTap: () =>
                        showConsentDialog(context, ConsentTexts.journal),
                    child: Text(
                      ConsentTexts.journal.title,
                      style: const TextStyle(
                        decoration: TextDecoration.underline,
                      ),
                    ),
                  ),
                  subtitle: Text(
                    child.journalConsent
                        ? 'Дано ${formatConsentDate(child.journalConsentAt)}'
                        : 'Не дано. Можно включить отдельно для этого ребёнка.',
                  ),
                  value: child.journalConsent,
                  onChanged: (granted) async {
                    try {
                      await ref
                          .read(childrenProvider.notifier)
                          .setJournalConsent(
                            childId: child.id,
                            granted: granted,
                          );
                    } catch (e) {
                      if (mounted) setState(() => _error = e.toString());
                    }
                  },
                ),
              ),
              const SizedBox(height: 12),
              OutlinedButton.icon(
                onPressed: child.journalConsent
                    ? () => context.push(
                        '/parent/children/${child.id}/safety-events',
                      )
                    : null,
                icon: const Icon(Icons.health_and_safety_outlined),
                label: const Text('Журнал безопасности'),
              ),
              const SizedBox(height: 12),
              ElevatedButton.icon(
                onPressed: _isLoadingToken ? null : () => _issueToken(child),
                icon: const Icon(Icons.vpn_key),
                label: Text(
                  _isLoadingToken ? 'Генерация...' : 'Выдать токен для входа',
                ),
              ),
              const SizedBox(height: 8),
              OutlinedButton.icon(
                onPressed: _isRevokingTokens
                    ? null
                    : () => _revokeTokens(child),
                icon: const Icon(Icons.logout),
                label: Text(
                  _isRevokingTokens
                      ? 'Отзыв токенов...'
                      : 'Отозвать все токены',
                ),
              ),
              if (_error != null) ...[
                const SizedBox(height: 8),
                Text(_error!, style: const TextStyle(color: Colors.red)),
              ],
              if (_token != null) ...[
                const SizedBox(height: 16),
                const Text(
                  'Скопируйте токен и передайте его ребёнку:',
                  style: TextStyle(fontWeight: FontWeight.w500),
                ),
                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.grey.shade100,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: SelectableText(
                    _token!,
                    style: const TextStyle(fontSize: 12),
                  ),
                ),
                const SizedBox(height: 8),
                OutlinedButton.icon(
                  onPressed: () {
                    Clipboard.setData(ClipboardData(text: _token!));
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(content: Text('Токен скопирован')),
                    );
                  },
                  icon: const Icon(Icons.copy),
                  label: const Text('Копировать'),
                ),
              ],
              const SizedBox(height: 24),
              TextButton.icon(
                onPressed: _deleteChild,
                icon: const Icon(Icons.delete_outline, color: Colors.red),
                label: const Text(
                  'Отозвать согласие и удалить профиль',
                  style: TextStyle(color: Colors.red),
                ),
              ),
            ],
          );
        },
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('Ошибка: $e')),
      ),
    );
  }
}
