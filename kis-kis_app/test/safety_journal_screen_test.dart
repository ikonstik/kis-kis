import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kis_kis_app/models/safety_event.dart';
import 'package:kis_kis_app/screens/parent/safety_journal_screen.dart';
import 'package:kis_kis_app/services/parent_service.dart';

void main() {
  testWidgets('parent sees safety journal events', (tester) async {
    final service = _FakeParentService();

    await tester.pumpWidget(
      ProviderScope(
        overrides: [parentServiceProvider.overrideWithValue(service)],
        child: const MaterialApp(home: SafetyJournalScreen(childId: 'child-1')),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Журнал безопасности'), findsOneWidget);
    expect(find.text('unsafe_content'), findsOneWidget);
    expect(find.text('Сообщение ребёнка'), findsOneWidget);
    expect(find.text('Источник: Сообщение'), findsOneWidget);
    expect(find.text('Действие: Заблокировано'), findsOneWidget);
    expect(service.requestedChildId, 'child-1');
  });
}

class _FakeParentService implements ParentService {
  String? requestedChildId;

  @override
  Future<SafetyEventPage> fetchSafetyEvents(
    String childId, {
    int limit = 20,
    int offset = 0,
  }) async {
    requestedChildId = childId;
    return SafetyEventPage(
      events: [
        SafetyEvent(
          id: 'event-1',
          childId: childId,
          userMessage: 'Сообщение ребёнка',
          matchedCategory: 'unsafe_content',
          source: 'prefilter',
          action: 'blocked',
          createdAt: DateTime(2026, 9, 28, 12),
        ),
      ],
      total: 1,
      limit: limit,
      offset: offset,
      hasMore: false,
    );
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}
