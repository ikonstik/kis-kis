class SafetyEvent {
  const SafetyEvent({
    required this.id,
    required this.childId,
    required this.userMessage,
    required this.matchedCategory,
    required this.source,
    required this.action,
    required this.createdAt,
  });

  factory SafetyEvent.fromJson(Map<String, dynamic> json) {
    return SafetyEvent(
      id: json['id'] as String,
      childId: json['child_id'] as String,
      userMessage: json['user_message'] as String,
      matchedCategory: json['matched_category'] as String,
      source: json['source'] as String,
      action: json['action'] as String,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  final String id;
  final String childId;
  final String userMessage;
  final String matchedCategory;
  final String source;
  final String action;
  final DateTime createdAt;

  String get categoryLabel =>
      const {
        'self_harm': 'Риск самоповреждения',
        'drugs': 'Наркотики',
        'adult': 'Контент 18+',
        'violence': 'Насилие',
        'weapons_or_hacking': 'Оружие или взлом',
        'gambling': 'Азартные игры',
        'academic_cheating': 'Списывание',
        'dangerous_output': 'Опасный ответ модели',
      }[matchedCategory] ??
      matchedCategory;

  String get sourceLabel =>
      source == 'output' ? 'Ответ ассистента' : 'Сообщение';

  String get actionLabel {
    switch (action) {
      case 'replaced':
        return 'Заменено';
      case 'logged':
        return 'Записано';
      default:
        return 'Заблокировано';
    }
  }
}

class SafetyEventPage {
  const SafetyEventPage({
    required this.events,
    required this.total,
    required this.limit,
    required this.offset,
    required this.hasMore,
  });

  factory SafetyEventPage.fromJson(Map<String, dynamic> json) {
    final events = json['events'] as List<dynamic>? ?? [];
    return SafetyEventPage(
      events: events
          .map((item) => SafetyEvent.fromJson(item as Map<String, dynamic>))
          .toList(),
      total: json['total'] as int? ?? events.length,
      limit: json['limit'] as int? ?? events.length,
      offset: json['offset'] as int? ?? 0,
      hasMore: json['has_more'] as bool? ?? false,
    );
  }

  final List<SafetyEvent> events;
  final int total;
  final int limit;
  final int offset;
  final bool hasMore;
}
