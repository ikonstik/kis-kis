class AppUser {
  const AppUser({
    required this.id,
    required this.email,
    required this.firebaseUid,
    required this.createdAt,
  });

  factory AppUser.fromJson(Map<String, dynamic> json) {
    return AppUser(
      id: json['id'] as String,
      email: json['email'] as String,
      firebaseUid: json['firebase_uid'] as String,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }

  final String id;
  final String email;
  final String firebaseUid;
  final DateTime createdAt;
}
