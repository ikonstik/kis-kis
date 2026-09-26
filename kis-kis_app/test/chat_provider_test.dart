import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kis_kis_app/models/assignment.dart';
import 'package:kis_kis_app/models/chat_message.dart';
import 'package:kis_kis_app/models/chat_session.dart';
import 'package:kis_kis_app/providers/chat_provider.dart';
import 'package:kis_kis_app/services/chat_service.dart';
import 'package:kis_kis_app/services/child_session_service.dart';

void main() {
  test('restores progress and protects skip from duplicate requests', () async {
    final chatService = _FakeChatService();
    final childService = _FakeChildSessionService();
    final container = ProviderContainer(
      overrides: [
        chatServiceProvider.overrideWithValue(chatService),
        childSessionServiceProvider.overrideWithValue(childService),
      ],
    );
    addTearDown(container.dispose);

    final controller = container.read(chatControllerProvider.notifier);
    await controller.loadActiveSession(kind: 'assignment');

    var state = container.read(chatControllerProvider);
    expect(state.sessionId, 'assignment-session');
    expect(state.assignmentAttempts, 3);
    expect(state.canSkip, isTrue);
    expect(state.taskPosition, 1);
    expect(state.tasksTotal, 2);

    final firstSkip = controller.skipCurrentTask();
    final duplicateSkip = controller.skipCurrentTask();
    await Future<void>.delayed(Duration.zero);
    expect(chatService.skipCalls, 1);

    chatService.skipCompleter.complete(
      const AssignmentSkipResult(
        reply: 'Теперь реши вторую задачу',
        progress: AssignmentProgress(
          attempts: 0,
          canSkip: false,
          taskPosition: 2,
          tasksTotal: 2,
        ),
      ),
    );
    await Future.wait([firstSkip, duplicateSkip]);

    state = container.read(chatControllerProvider);
    expect(state.isSkipping, isFalse);
    expect(state.canSkip, isFalse);
    expect(state.taskPosition, 2);
    expect(state.messages, hasLength(2));
    expect(state.messages.last.content, 'Теперь реши вторую задачу');
  });
}

class _FakeChatService implements ChatService {
  int skipCalls = 0;
  final skipCompleter = Completer<AssignmentSkipResult>();

  @override
  Future<List<ChatSession>> fetchSessions(
    String childId, {
    int limit = 20,
    int offset = 0,
    String kind = 'chat',
  }) async {
    final now = DateTime(2026, 9, 26);
    return [
      ChatSession(
        id: 'assignment-session',
        childId: childId,
        title: 'Задание',
        kind: 'assignment',
        isActive: true,
        createdAt: now,
        updatedAt: now,
      ),
    ];
  }

  @override
  Future<MessagePage> fetchMessages(
    String sessionId,
    String childId, {
    int limit = 50,
    String? beforeId,
  }) async {
    return MessagePage(
      messages: const [],
      total: 0,
      sessionId: sessionId,
      sessionTitle: 'Задание',
      limit: limit,
      hasMore: false,
    );
  }

  @override
  Future<AssignmentProgress> fetchAssignmentProgress({
    required String sessionId,
    required String childId,
  }) async {
    return const AssignmentProgress(
      attempts: 3,
      canSkip: true,
      taskPosition: 1,
      tasksTotal: 2,
    );
  }

  @override
  Future<AssignmentSkipResult> skipAssignmentTask({
    required String sessionId,
    required String childId,
  }) {
    skipCalls++;
    return skipCompleter.future;
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeChildSessionService implements ChildSessionService {
  @override
  Future<ChildSession?> loadSession() async {
    return ChildSession(
      childId: 'child-1',
      accessToken: 'token',
      expiresAt: DateTime.now().add(const Duration(hours: 1)),
    );
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}
