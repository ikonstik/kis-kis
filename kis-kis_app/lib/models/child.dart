const avatarTypes = ['fox', 'bear', 'owl', 'cat', 'dog'];

const avatarLabels = {
  'fox': 'Лисёнок',
  'bear': 'Медвежонок',
  'owl': 'Совёнок',
  'cat': 'Котик',
  'dog': 'Пёсик',
};

const teachingProfiles = ['helper', 'mentor', 'coach'];

const teachingProfileLabels = {
  'helper': 'Помощник',
  'mentor': 'Наставник',
  'coach': 'Тренер',
};

const safetyLevels = ['standard', 'strict'];

const safetyLevelLabels = {'standard': 'Стандартная', 'strict': 'Усиленная'};

class Child {
  const Child({
    required this.id,
    required this.parentId,
    required this.name,
    required this.avatarType,
    this.grade,
    this.teachingProfile = 'mentor',
    this.safetyLevel = 'standard',
    this.customInstructions,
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
      teachingProfile: json['teaching_profile'] as String? ?? 'mentor',
      safetyLevel: json['safety_level'] as String? ?? 'standard',
      customInstructions: json['custom_instructions'] as String?,
      starsEarned: json['stars_earned'] as int? ?? 0,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  Map<String, dynamic> toCreateJson() => {
    'name': name,
    if (grade != null) 'grade': grade,
    'avatar_type': avatarType,
    'teaching_profile': teachingProfile,
    'safety_level': safetyLevel,
    if (customInstructions != null) 'custom_instructions': customInstructions,
  };

  final String id;
  final String parentId;
  final String name;
  final String avatarType;
  final int? grade;
  final String teachingProfile;
  final String safetyLevel;
  final String? customInstructions;
  final int starsEarned;
  final DateTime createdAt;

  String get gradeLabel => grade != null ? '$grade класс' : 'Класс не указан';

  String get avatarLabel => avatarLabels[avatarType] ?? avatarType;

  String get teachingProfileLabel =>
      teachingProfileLabels[teachingProfile] ?? teachingProfile;

  String get safetyLevelLabel => safetyLevelLabels[safetyLevel] ?? safetyLevel;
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
