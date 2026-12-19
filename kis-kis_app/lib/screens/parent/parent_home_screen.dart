import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../models/child.dart';
import '../../providers/app_providers.dart';
import '../../providers/experiment_version.dart';
import '../../services/auth_service.dart';
import '../../services/child_session_service.dart';
import '../../theme/app_colors.dart';
import '../../widgets/appear.dart';
import 'experiment_version_screen.dart';

class ParentHomeScreen extends ConsumerWidget {
  const ParentHomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final childrenAsync = ref.watch(childrenProvider);
    final userAsync = ref.watch(appUserProvider);
    final version = ref.watch(experimentVersionProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Мои дети'),
        actions: [
          if (experimentVersionsEnabled)
            IconButton(
              tooltip: 'Выбор версии для показа (${version.label})',
              icon: const Icon(Icons.swap_horiz),
              onPressed: () async {
                final selected = await Navigator.of(context)
                    .push<ExperimentVersion>(
                      MaterialPageRoute<ExperimentVersion>(
                        builder: (_) => ExperimentVersionScreen(
                          currentVersion: version,
                        ),
                      ),
                    );
                if (context.mounted && selected != null) {
                  ref.read(experimentVersionProvider.notifier).state = selected;
                }
              },
            ),
          IconButton(
            onPressed: () => context.push('/parent/privacy'),
            icon: const Icon(Icons.privacy_tip_outlined),
            tooltip: 'Конфиденциальность',
          ),
          IconButton(
            onPressed: () async {
              ref.read(experimentVersionProvider.notifier).state =
                  ExperimentVersion.normal;
              await ref.read(childSessionServiceProvider).clearSession();
              await ref.read(authServiceProvider).signOut();
              if (context.mounted) context.go('/');
            },
            icon: const Icon(Icons.logout_rounded),
            tooltip: 'Выйти',
          ),
        ],
      ),
      body: RefreshIndicator(
        color: AppColors.clay,
        onRefresh: () => ref.read(childrenProvider.notifier).refresh(),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 100),
          children: [
            userAsync.when(
              data: (user) => Appear(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      user != null ? 'Привет, ${user.email}' : '',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    if (user?.processingRestricted == true) ...[
                      const SizedBox(height: 8),
                      const Text(
                        'Обработка ограничена. Чат и задания остановлены, '
                        'кабинет доступен.',
                        style: TextStyle(color: AppColors.cocoaMuted),
                      ),
                    ],
                  ],
                ),
              ),
              loading: () => const SizedBox.shrink(),
              error: (_, _) => const SizedBox.shrink(),
            ),
            const SizedBox(height: 8),
            Appear(
              index: 1,
              child: Text(
                'Добавьте ребёнка и выдайте ему токен для входа на его устройстве.',
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: AppColors.cocoaMuted,
                  height: 1.4,
                ),
              ),
            ),
            const SizedBox(height: 20),
            childrenAsync.when(
              data: (children) {
                if (children.isEmpty) {
                  return const Appear(
                    index: 2,
                    child: Card(
                      child: Padding(
                        padding: EdgeInsets.all(28),
                        child: Text(
                          'Пока нет детей. Нажмите + чтобы добавить первого.',
                          textAlign: TextAlign.center,
                        ),
                      ),
                    ),
                  );
                }
                return Column(
                  children: [
                    for (var i = 0; i < children.length; i++)
                      Appear(
                        index: i + 2,
                        child: _ChildCard(child: children[i]),
                      ),
                  ],
                );
              },
              loading: () => const Center(child: CircularProgressIndicator()),
              error: (e, _) => Text('Ошибка: $e'),
            ),
          ],
        ),
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: userAsync.maybeWhen(
          data: (user) => user?.processingRestricted == true
              ? null
              : () => context.push('/parent/children/add'),
          orElse: () => () => context.push('/parent/children/add'),
        ),
        icon: const Icon(Icons.add_rounded),
        label: const Text('Добавить'),
      ),
    );
  }
}

class _ChildCard extends StatelessWidget {
  const _ChildCard({required this.child});

  final Child child;

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: InkWell(
        borderRadius: BorderRadius.circular(22),
        onTap: () => context.push('/parent/children/${child.id}'),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              CircleAvatar(
                radius: 26,
                backgroundColor: AppColors.blush,
                child: Text(
                  _emoji(child.avatarType),
                  style: const TextStyle(fontSize: 24),
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      child.name,
                      style: const TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 17,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      '${child.avatarLabel} · ${child.gradeLabel}',
                      style: const TextStyle(color: AppColors.cocoaMuted),
                    ),
                  ],
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 6,
                ),
                decoration: BoxDecoration(
                  color: AppColors.sand,
                  borderRadius: BorderRadius.circular(14),
                ),
                child: Text(
                  '${child.starsEarned} ★',
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
              ),
              const SizedBox(width: 4),
              const Icon(
                Icons.chevron_right_rounded,
                color: AppColors.cocoaMuted,
              ),
            ],
          ),
        ),
      ),
    );
  }

  String _emoji(String type) {
    return switch (type) {
      'fox' => '🦊',
      'bear' => '🐻',
      'owl' => '🦉',
      'dog' => '🐶',
      _ => '🐱',
    };
  }
}
