class ChatSession {
  const ChatSession({
    required this.id,
    required this.childId,
    required this.title,
    this.subject,
    this.parentSummary,
    this.safetyNotes,
    this.kind = 'chat',
    required this.isActive,
    required this.createdAt,
    required this.updatedAt,
  });

  factory ChatSession.fromJson(Map<String, dynamic> json) {
    return ChatSession(
      id: json['id'] as String,
      childId: json['child_id'] as String,
      title: json['title'] as String,
      subject: json['subject'] as String?,
      parentSummary: json['parent_summary'] as String?,
      safetyNotes: json['safety_notes'] as String?,
      kind: json['kind'] as String? ?? 'chat',
      isActive: json['is_active'] as bool? ?? false,
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
    );
  }

  final String id;
  final String childId;
  final String title;
  final String? subject;
  final String? parentSummary;
  final String? safetyNotes;
  final String kind;
  final bool isActive;
  final DateTime createdAt;
  final DateTime updatedAt;
}
