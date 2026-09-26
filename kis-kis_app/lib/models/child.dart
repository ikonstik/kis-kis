const avatarTypes = ['fox', 'bear', 'owl', 'cat', 'dog'];

const avatarLabels = {
  'fox': 'Лисёнок',
  'bear': 'Медвежонок',
  'owl': 'Совёнок',
  'cat': 'Котик',
  'dog': 'Пёсик',
};

const contentFilterModes = ['none', 'school', 'custom'];

const contentFilterLabels = {
  'none': 'Нет цензуры',
  'school': 'Только школа и эрудиция',
  'custom': 'Своё условие',
};

class Child {
  const Child({
    required this.id,
    required this.parentId,
    required this.name,
    required this.avatarType,
    this.grade,
    this.contentFilterMode = 'school',
    this.customContentRule,
    this.starsEarned = 0,
    required this.createdAt,
  });

  factory Child.fromJson(Map<String, dynamic> json) {
    return Child(
      id: json['id'] as String,
      parentId: json['parent_id'] as String,
      name: json['name'] as String,
      avatarType: json['avatar_type'] as String? ?? 'cat',
      grade: json['grade'] as int?,
      contentFilterMode: json['content_filter_mode'] as String? ?? 'school',
      customContentRule: json['custom_content_rule'] as String?,
      starsEarned: json['stars_earned'] as int? ?? 0,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  Map<String, dynamic> toCreateJson() => {
    'name': name,
    if (grade != null) 'grade': grade,
    'avatar_type': avatarType,
    'content_filter_mode': contentFilterMode,
    if (customContentRule != null) 'custom_content_rule': customContentRule,
  };

  final String id;
  final String parentId;
  final String name;
  final String avatarType;
  final int? grade;
  final String contentFilterMode;
  final String? customContentRule;
  final int starsEarned;
  final DateTime createdAt;

  String get gradeLabel => grade != null ? '$grade класс' : 'Класс не указан';

  String get avatarLabel => avatarLabels[avatarType] ?? avatarType;

  String get contentFilterLabel =>
      contentFilterLabels[contentFilterMode] ?? contentFilterMode;
}

class ChildToken {
  const ChildToken({
    required this.accessToken,
    required this.childId,
    required this.expiresIn,
  });

  factory ChildToken.fromJson(Map<String, dynamic> json) {
    return ChildToken(
      accessToken: json['access_token'] as String,
      childId: json['child_id'] as String,
      expiresIn: json['expires_in'] as int,
    );
  }

  final String accessToken;
  final String childId;
  final int expiresIn;
}
