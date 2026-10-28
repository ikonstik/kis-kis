import 'package:flutter_test/flutter_test.dart';
import 'package:kis_kis_app/models/assignment.dart';
import 'package:kis_kis_app/services/chat_service.dart';

void main() {
  test('parses assignment draft batch for parent composer', () {
    final batch = AssignmentDraftBatch.fromJson({
      'title': 'Задания: дроби',
      'candidates': [
        {'prompt': 'Что больше: 1/2 или 1/3?', 'answer': '1/2'},
      ],
    });
    expect(batch.title, 'Задания: дроби');
    expect(batch.candidates.single.toJson(), {
      'prompt': 'Что больше: 1/2 или 1/3?',
      'answer': '1/2',
    });
  });

  test('parses assignment task attempts and parent instructions', () {
    final assignment = Assignment.fromJson({
      'id': 'assignment-1',
      'child_id': 'child-1',
      'source_session_id': 'source-1',
      'chat_session_id': 'chat-1',
      'parent_instructions': 'Добавить задачи на скорость',
      'title': 'Физика',
      'status': 'open',
      'created_at': '2026-09-26T12:00:00Z',
      'tasks': [
        {
          'id': 'task-1',
          'position': 1,
          'prompt': 'Найди скорость',
          'status': 'skipped',
          'attempts': 3,
        },
      ],
    });

    expect(assignment.parentInstructions, 'Добавить задачи на скорость');
    expect(assignment.tasks.single.attempts, 3);
    expect(assignment.tasks.single.isSkipped, isTrue);
  });

  test('parses snake_case assignment progress contracts', () {
    final progress = AssignmentProgress.fromJson({
      'attempts': 3,
      'can_skip': true,
      'task_position': 2,
      'tasks_total': 4,
      'status': 'open',
    });
    final chunk = StreamChunk.fromJson({
      'content': '',
      'done': true,
      'attempts': 3,
      'can_skip': true,
      'task_position': 2,
      'tasks_total': 4,
    });
    final skip = AssignmentSkipResult.fromJson({
      'reply': 'Следующая задача',
      'progress': {
        'attempts': 0,
        'can_skip': false,
        'task_position': 3,
        'tasks_total': 4,
      },
    });

    expect(progress.canSkip, isTrue);
    expect(progress.taskPosition, 2);
    expect(chunk.attempts, 3);
    expect(chunk.canSkip, isTrue);
    expect(skip.reply, 'Следующая задача');
    expect(skip.progress.taskPosition, 3);
  });
}
