import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kis_kis_app/models/assignment.dart';
import 'package:kis_kis_app/models/chat_message.dart';
import 'package:kis_kis_app/screens/parent/assignment_history_screen.dart';
import 'package:kis_kis_app/services/chat_service.dart';
import 'package:kis_kis_app/services/parent_service.dart';

void main() {
  testWidgets('parent sees task progress and execution messages', (
    tester,
  ) async {
    final now = DateTime(2026, 9, 26, 12);
    final assignment = Assignment(
      id: 'assignment-1',
      childId: 'child-1',
      chatSessionId: 'session-1',
      title: 'Скорость',
      parentInstructions: 'Добавить задачу про велосипед',
      status: 'completed',
      starsAwarded: 1,
      starsPossible: 2,
      tasksTotal: 2,
      tasksCorrect: 1,
      createdAt: now,
      tasks: [
        AssignmentTask(
          id: 'task-1',
          position: 1,
          prompt: 'Найди скорость',
          status: 'correct',
          childAnswer: '10 км/ч',
          feedback: 'Верно',
          stars: 1,
          attempts: 1,
        ),
        const AssignmentTask(
          id: 'task-2',
          position: 2,
          prompt: 'Найди время',
          status: 'skipped',
          feedback: 'Раздели путь на скорость',
          stars: 1,
          attempts: 3,
        ),
      ],
    );
    final parentService = _FakeParentService(assignment);
    final chatService = _FakeChatService([
      ChatMessage(
        id: 'message-1',
        chatSessionId: 'session-1',
        content: '10 км/ч',
        role: MessageRole.user,
        createdAt: now,
      ),
      ChatMessage(
        id: 'message-2',
        chatSessionId: 'session-1',
        content: 'Верно! +1 ★',
        role: MessageRole.assistant,
        createdAt: now.add(const Duration(seconds: 1)),
      ),
    ]);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          parentServiceProvider.overrideWithValue(parentService),
          chatServiceProvider.overrideWithValue(chatService),
        ],
        child: const MaterialApp(
          home: AssignmentHistoryScreen(
            childId: 'child-1',
            assignmentId: 'assignment-1',
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Скорость'), findsOneWidget);
    expect(find.textContaining('Пропущено: 1'), findsOneWidget);
    expect(find.text('Задача 1 · Верно'), findsOneWidget);
    expect(find.text('Задача 2 · Пропущено'), findsOneWidget);
    expect(find.text('История выполнения'), findsOneWidget);
    expect(find.text('10 км/ч'), findsOneWidget);
    expect(find.textContaining('Верно!'), findsOneWidget);
  });
}

class _FakeParentService implements ParentService {
  _FakeParentService(this.assignment);

  final Assignment assignment;

  @override
  Future<AssignmentList> fetchAssignments(String childId) async {
    return AssignmentList(
      assignments: [assignment],
      total: 1,
      starsEarned: assignment.starsAwarded,
    );
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeChatService implements ChatService {
  _FakeChatService(this.messages);

  final List<ChatMessage> messages;

  @override
  Future<MessagePage> fetchMessages(
    String sessionId,
    String childId, {
    int limit = 50,
    String? beforeId,
  }) async {
    return MessagePage(
      messages: messages,
      total: messages.length,
      sessionId: sessionId,
      sessionTitle: 'Скорость',
      limit: limit,
      hasMore: false,
    );
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}
