import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../models/child.dart';
import '../../providers/app_providers.dart';
import '../../services/auth_service.dart';
import '../../services/child_session_service.dart';

class ParentHomeScreen extends ConsumerWidget {
  const ParentHomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final childrenAsync = ref.watch(childrenProvider);
    final userAsync = ref.watch(appUserProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Мои дети'),
        actions: [
          IconButton(
            onPressed: () async {
              await ref.read(childSessionServiceProvider).clearSession();
              await ref.read(authServiceProvider).signOut();
              if (context.mounted) context.go('/');
            },
            icon: const Icon(Icons.logout),
            tooltip: 'Выйти',
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () => ref.read(childrenProvider.notifier).refresh(),
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            userAsync.when(
              data: (user) => Text(
                user != null ? 'Привет, ${user.email}' : '',
                style: Theme.of(context).textTheme.titleMedium,
              ),
              loading: () => const SizedBox.shrink(),
              error: (_, __) => const SizedBox.shrink(),
            ),
            const SizedBox(height: 8),
            Text(
              'Добавьте ребёнка и выдайте ему токен для входа на его устройстве.',
              style: TextStyle(color: Colors.grey.shade700),
            ),
            const SizedBox(height: 16),
            childrenAsync.when(
              data: (children) {
                if (children.isEmpty) {
                  return const Card(
                    child: Padding(
                      padding: EdgeInsets.all(24),
                      child: Text(
                        'Пока нет детей. Нажмите + чтобы добавить первого.',
                        textAlign: TextAlign.center,
                      ),
                    ),
                  );
                }
                return Column(
                  children: children
                      .map((child) => _ChildCard(child: child))
                      .toList(),
                );
              },
              loading: () => const Center(child: CircularProgressIndicator()),
              error: (e, _) => Text('Ошибка: $e'),
            ),
          ],
        ),
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => context.push('/parent/children/add'),
        icon: const Icon(Icons.add),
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
      child: ListTile(
        contentPadding: const EdgeInsets.all(16),
        leading: CircleAvatar(
          backgroundColor: Theme.of(
            context,
          ).colorScheme.primary.withValues(alpha: 0.15),
          child: Text(_emoji(child.avatarType)),
        ),
        title: Text(
          child.name,
          style: const TextStyle(fontWeight: FontWeight.w600),
        ),
        subtitle: Text(
          '${child.avatarLabel} · ${child.gradeLabel} · ${child.starsEarned} ★',
        ),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => context.push('/parent/children/${child.id}'),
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
