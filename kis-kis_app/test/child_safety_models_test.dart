import 'package:flutter_test/flutter_test.dart';
import 'package:kis_kis_app/models/child.dart';
import 'package:kis_kis_app/models/safety_event.dart';

void main() {
  test('Child uses teaching and safety settings contract', () {
    final child = Child.fromJson({
      'id': 'child-1',
      'parent_id': 'parent-1',
      'name': 'Маша',
      'avatar_type': 'cat',
      'grade': 4,
      'teaching_profile': 'coach',
      'safety_level': 'strict',
      'custom_instructions': 'Больше примеров',
      'stars_earned': 3,
      'created_at': '2026-09-28T12:00:00Z',
    });

    expect(child.teachingProfile, 'coach');
    expect(child.teachingProfileLabel, 'Тренер');
    expect(child.safetyLevel, 'strict');
    expect(child.customInstructions, 'Больше примеров');
    expect(child.toCreateJson(), {
      'name': 'Маша',
      'grade': 4,
      'avatar_type': 'cat',
      'teaching_profile': 'coach',
      'safety_level': 'strict',
      'custom_instructions': 'Больше примеров',
    });
  });

  test('Child applies backend defaults when settings are absent', () {
    final child = Child.fromJson({
      'id': 'child-1',
      'parent_id': 'parent-1',
      'name': 'Маша',
      'avatar_type': 'cat',
      'created_at': '2026-09-28T12:00:00Z',
    });

    expect(child.teachingProfile, 'mentor');
    expect(child.safetyLevel, 'standard');
    expect(child.customInstructions, isNull);
  });

  test('SafetyEventPage parses pagination and event fields', () {
    final page = SafetyEventPage.fromJson({
      'events': [
        {
          'id': 'event-1',
          'child_id': 'child-1',
          'user_message': 'Сообщение',
          'matched_category': 'unsafe_content',
          'source': 'prefilter',
          'action': 'blocked',
          'created_at': '2026-09-28T12:00:00Z',
        },
      ],
      'total': 21,
      'limit': 20,
      'offset': 0,
      'has_more': true,
    });

    expect(page.events.single.userMessage, 'Сообщение');
    expect(page.events.single.action, 'blocked');
    expect(page.events.single.actionLabel, 'Заблокировано');
    expect(
      SafetyEvent(
        id: 'event-2',
        childId: 'child-1',
        userMessage: 'Сообщение',
        matchedCategory: 'drugs',
        source: 'input',
        action: 'logged',
        createdAt: DateTime.utc(2026, 10, 23),
      ).actionLabel,
      'Записано',
    );
    expect(page.total, 21);
    expect(page.hasMore, isTrue);
  });
}
