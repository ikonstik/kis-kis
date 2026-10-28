class ConsentFact {
  const ConsentFact({
    required this.consentType,
    required this.granted,
    required this.decidedAt,
    this.childId,
    this.grantedAt,
    this.withdrawnAt,
    this.textVersion,
    this.textTitle,
  });

  factory ConsentFact.fromJson(Map<String, dynamic> json) {
    return ConsentFact(
      consentType: json['consent_type'] as String,
      granted: json['granted'] as bool? ?? false,
      decidedAt: DateTime.parse(json['decided_at'] as String),
      childId: json['child_id'] as String?,
      grantedAt: json['granted_at'] == null
          ? null
          : DateTime.parse(json['granted_at'] as String),
      withdrawnAt: json['withdrawn_at'] == null
          ? null
          : DateTime.parse(json['withdrawn_at'] as String),
      textVersion: json['text_version'] as String?,
      textTitle: json['text_title'] as String?,
    );
  }

  final String consentType;
  final bool granted;
  final DateTime decidedAt;
  final String? childId;
  final DateTime? grantedAt;
  final DateTime? withdrawnAt;
  final String? textVersion;
  final String? textTitle;
}

class AppUser {
  const AppUser({
    required this.id,
    required this.email,
    required this.createdAt,
    this.processingRestricted = false,
    this.parentConsent = true,
    this.parentConsentAt,
    this.legalRepConsent = false,
    this.legalRepConsentAt,
    this.journalConsent = false,
    this.journalConsentAt,
    this.consents = const [],
  });

  factory AppUser.fromJson(Map<String, dynamic> json) {
    final consents = (json['consents'] as List<dynamic>? ?? [])
        .map((item) => ConsentFact.fromJson(item as Map<String, dynamic>))
        .toList();
    return AppUser(
      id: json['id'] as String,
      email: json['email'] as String,
      createdAt: DateTime.parse(json['created_at'] as String),
      processingRestricted: json['processing_restricted'] as bool? ?? false,
      parentConsent: json['parent_consent'] as bool? ?? true,
      parentConsentAt: json['parent_consent_at'] == null
          ? null
          : DateTime.parse(json['parent_consent_at'] as String),
      legalRepConsent: json['legal_rep_consent'] as bool? ?? false,
      legalRepConsentAt: json['legal_rep_consent_at'] == null
          ? null
          : DateTime.parse(json['legal_rep_consent_at'] as String),
      journalConsent: json['journal_consent'] as bool? ?? false,
      journalConsentAt: json['journal_consent_at'] == null
          ? null
          : DateTime.parse(json['journal_consent_at'] as String),
      consents: consents,
    );
  }

  final String id;
  final String email;
  final DateTime createdAt;
  final bool processingRestricted;
  final bool parentConsent;
  final DateTime? parentConsentAt;
  final bool legalRepConsent;
  final DateTime? legalRepConsentAt;
  final bool journalConsent;
  final DateTime? journalConsentAt;
  final List<ConsentFact> consents;

  ConsentFact? consentByType(String type) {
    for (final item in consents) {
      if (item.consentType == type && item.childId == null) {
        return item;
      }
    }
    return null;
  }
}
