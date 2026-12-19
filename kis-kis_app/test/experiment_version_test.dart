import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kis_kis_app/models/assignment.dart';
import 'package:kis_kis_app/models/child.dart';
import 'package:kis_kis_app/providers/app_providers.dart';
import 'package:kis_kis_app/providers/experiment_version.dart';
import 'package:kis_kis_app/screens/parent/add_child_screen.dart';
import 'package:kis_kis_app/screens/parent/child_detail_screen.dart';
import 'package:kis_kis_app/screens/parent/experiment_version_screen.dart';
import 'package:kis_kis_app/services/parent_service.dart';

void main() {
  testWidgets('changing variants updates the same parent profile', (tester) async {
    tester.view.physicalSize = const Size(800, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final container = ProviderContainer(overrides: [
      childrenProvider.overrideWith(_DemoChildren.new),
      parentServiceProvider.overrideWithValue(_DemoParentService()),
    ]);
    addTearDown(container.dispose);
    await tester.pumpWidget(UncontrolledProviderScope(
      container: container,
      child: const MaterialApp(home: ChildDetailScreen(childId: 'demo-child')),
    ));
    await tester.pumpAndSettle();

    Future<void> check(
      ExperimentVersion version, {
      required bool history,
      required bool settings,
      required bool assignments,
    }) async {
      container.read(experimentVersionProvider.notifier).state = version;
      await tester.pumpAndSettle();
      expect(find.text('История сообщений'), history ? findsOneWidget : findsNothing);
      expect(find.text('Изменить настройки'), settings ? findsOneWidget : findsNothing);
      expect(find.text('Задания'), assignments ? findsOneWidget : findsNothing);
      expect(find.text('Журнал безопасности'), findsOneWidget);
    }

    await check(ExperimentVersion.a, history: false, settings: false, assignments: false);
    await check(ExperimentVersion.b, history: true, settings: false, assignments: false);
    await check(ExperimentVersion.c, history: true, settings: true, assignments: false);
    await check(ExperimentVersion.normal, history: true, settings: true, assignments: true);
  });

  testWidgets('new child form also respects the version', (tester) async {
    final container = ProviderContainer();
    addTearDown(container.dispose);
    await tester.pumpWidget(UncontrolledProviderScope(
      container: container,
      child: const MaterialApp(home: AddChildScreen()),
    ));
    for (final version in [ExperimentVersion.a, ExperimentVersion.b]) {
      container.read(experimentVersionProvider.notifier).state = version;
      await tester.pumpAndSettle();
      expect(find.text('Стиль обучения'), findsNothing);
      expect(find.byType(TextFormField), findsOneWidget);
    }
    container.read(experimentVersionProvider.notifier).state = ExperimentVersion.c;
    await tester.pumpAndSettle();
    expect(find.text('Стиль обучения'), findsOneWidget);
    expect(find.byType(TextFormField), findsNWidgets(2));
    expect(find.text('Уровень безопасности'), findsNothing);
    container.read(experimentVersionProvider.notifier).state = ExperimentVersion.normal;
    await tester.pumpAndSettle();
    expect(find.text('Уровень безопасности'), findsOneWidget);
  });

  testWidgets('version picker returns the selected version', (tester) async {
    ExperimentVersion? selected;
    await tester.pumpWidget(MaterialApp(home: Builder(builder: (context) {
      return Scaffold(body: TextButton(
        onPressed: () async {
          selected = await Navigator.of(context).push<ExperimentVersion>(
            MaterialPageRoute<ExperimentVersion>(builder: (_) =>
              const ExperimentVersionScreen(currentVersion: ExperimentVersion.a)),
          );
        },
        child: const Text('Выбрать'),
      ));
    })));
    await tester.tap(find.text('Выбрать'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Версия C'));
    await tester.pumpAndSettle();
    expect(selected, ExperimentVersion.c);
  });
}

class _DemoChildren extends ChildrenNotifier {
  @override
  Future<List<Child>> build() async => [
    Child(
      id: 'demo-child',
      parentId: 'demo-parent',
      name: 'Тестовый профиль',
      avatarType: 'cat',
      createdAt: DateTime(2026, 12, 1),
    ),
  ];
}

class _DemoParentService implements ParentService {
  @override
  Future<AssignmentList> fetchAssignments(String childId) async =>
      const AssignmentList(assignments: [], total: 0, starsEarned: 0);

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}
