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

const teachingProfileDescriptions = {
  'helper':
      'Отвечает коротко и простыми словами. В конце задаёт один вопрос, '
      'чтобы проверить, понял ли ребёнок.',
  'mentor':
      'Сначала приводит понятный пример из жизни, затем ведёт тему по шагам. '
      'Готовый ответ не называет, даже если ребёнок просит: даёт один признак '
      'и задаёт вопрос. В конце задаёт несколько вопросов.',
  'coach':
      'Готовый ответ не называет. На просьбу «скажи ответ» говорит, что не даёт '
      'его, и задаёт один наводящий вопрос.',
};

const safetyLevels = ['standard', 'strict'];

const safetyLevelLabels = {'standard': 'Стандартная', 'strict': 'Усиленная'};

const safetyLevelDescriptions = {
  'standard':
      'Блокируются запросы про самоповреждение и суицид, наркотики, '
      'контент 18+, насилие («как убить»), изготовление оружия или взрывчатки '
      'и взлом аккаунтов. Учебный разбор вреда и профилактики может пройти. '
      'Этот набор отключить нельзя.',
  'strict':
      'Всё из стандартного режима, плюс азартные игры (казино, ставки) '
      'и списывание (готовый ответ, «сделай за меня», шпаргалка).',
};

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
    this.journalConsent = false,
    this.legalRepConsent = true,
    this.journalConsentAt,
    this.legalRepConsentAt,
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
      journalConsent: json['journal_consent'] as bool? ?? false,
      legalRepConsent: json['legal_rep_consent'] as bool? ?? true,
      journalConsentAt: json['journal_consent_at'] == null
          ? null
          : DateTime.parse(json['journal_consent_at'] as String),
      legalRepConsentAt: json['legal_rep_consent_at'] == null
          ? null
          : DateTime.parse(json['legal_rep_consent_at'] as String),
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
  final bool journalConsent;
  final bool legalRepConsent;
  final DateTime? journalConsentAt;
  final DateTime? legalRepConsentAt;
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
