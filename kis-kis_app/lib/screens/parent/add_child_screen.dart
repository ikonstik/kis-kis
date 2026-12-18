import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../models/child.dart';
import '../../providers/app_providers.dart';
import '../../providers/experiment_version.dart';

class AddChildScreen extends ConsumerStatefulWidget {
  const AddChildScreen({super.key});

  @override
  ConsumerState<AddChildScreen> createState() => _AddChildScreenState();
}

class _AddChildScreenState extends ConsumerState<AddChildScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _customInstructionsController = TextEditingController();
  int? _grade;
  String _avatarType = 'cat';
  String _teachingProfile = 'mentor';
  String _safetyLevel = 'standard';
  bool _isLoading = false;
  String? _error;

  @override
  void dispose() {
    _nameController.dispose();
    _customInstructionsController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final version = ref.read(experimentVersionProvider);
    if (!_formKey.currentState!.validate()) return;

    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      await ref
          .read(childrenProvider.notifier)
          .addChild(
            name: _nameController.text,
            grade: _grade,
            avatarType: _avatarType,
            teachingProfile: version.showsPreferences
                ? _teachingProfile
                : 'mentor',
            safetyLevel: version.isExperiment ? 'standard' : _safetyLevel,
            customInstructions: version.showsPreferences
                ? _customInstructionsController.text
                : '',
          );
      if (mounted) context.pop();
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final version = ref.watch(experimentVersionProvider);
    return Scaffold(
      appBar: AppBar(title: const Text('Новый ребёнок')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                TextFormField(
                  controller: _nameController,
                  decoration: const InputDecoration(labelText: 'Имя'),
                  validator: (v) =>
                      v == null || v.trim().isEmpty ? 'Введите имя' : null,
                ),
                const SizedBox(height: 16),
                DropdownButtonFormField<int>(
                  initialValue: _grade,
                  decoration: const InputDecoration(labelText: 'Класс'),
                  items: [
                    const DropdownMenuItem(
                      value: null,
                      child: Text('Не указан'),
                    ),
                    ...List.generate(
                      11,
                      (i) => DropdownMenuItem(
                        value: i + 1,
                        child: Text('${i + 1} класс'),
                      ),
                    ),
                  ],
                  onChanged: (v) => setState(() => _grade = v),
                ),
                const SizedBox(height: 16),
                Text('Аватар', style: Theme.of(context).textTheme.titleSmall),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  children: avatarTypes.map((type) {
                    final selected = _avatarType == type;
                    return ChoiceChip(
                      label: Text(avatarLabels[type] ?? type),
                      selected: selected,
                      onSelected: (_) => setState(() => _avatarType = type),
                    );
                  }).toList(),
                ),
                const SizedBox(height: 20),
                if (version.showsPreferences) ...[
                  Text(
                    'Стиль обучения',
                    style: Theme.of(context).textTheme.titleSmall,
                  ),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    children: teachingProfiles.map((profile) {
                      return ChoiceChip(
                        label: Text(teachingProfileLabels[profile] ?? profile),
                        selected: _teachingProfile == profile,
                        onSelected: (_) =>
                            setState(() => _teachingProfile = profile),
                      );
                    }).toList(),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    teachingProfileDescriptions[_teachingProfile] ?? '',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  const SizedBox(height: 20),
                ],
                if (!version.isExperiment) ...[
                  Text(
                    'Уровень безопасности',
                    style: Theme.of(context).textTheme.titleSmall,
                  ),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    children: safetyLevels.map((level) {
                      return ChoiceChip(
                        label: Text(safetyLevelLabels[level] ?? level),
                        selected: _safetyLevel == level,
                        onSelected: (_) => setState(() => _safetyLevel = level),
                      );
                    }).toList(),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    safetyLevelDescriptions[_safetyLevel] ?? '',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  const SizedBox(height: 16),
                ],
                if (version.showsPreferences) ...[
                  TextFormField(
                    controller: _customInstructionsController,
                    minLines: 3,
                    maxLines: 5,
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
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Text(_error!, style: const TextStyle(color: Colors.red)),
                ],
                const SizedBox(height: 24),
                ElevatedButton(
                  onPressed: _isLoading ? null : _submit,
                  child: _isLoading
                      ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Text('Сохранить'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
