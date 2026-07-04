import 'package:flutter/foundation.dart';

/// Конфигурация API-бэкенда.
///
/// Сборка для демо / продакшена:
/// ```bash
/// flutter build apk --release \
///   --dart-define=APP_ENV=production \
///   --dart-define=API_BASE_URL=https://api.example.com
/// ```
class ApiConfig {
  ApiConfig._();

  static const String _envBaseUrl = String.fromEnvironment('API_BASE_URL');
  static const String appEnv = String.fromEnvironment(
    'APP_ENV',
    defaultValue: 'development',
  );

  static bool get isProduction =>
      appEnv == 'production' || appEnv == 'prod' || appEnv == 'staging';

  static String get baseUrl {
    if (_envBaseUrl.isNotEmpty) return _envBaseUrl;

    if (kIsWeb) return 'http://localhost:8000';

    switch (defaultTargetPlatform) {
      case TargetPlatform.android:
        return 'http://10.0.2.2:8000';
      case TargetPlatform.iOS:
        return 'http://localhost:8000';
      default:
        return 'http://localhost:8000';
    }
  }

  static const String apiPrefix = '/api/v1';
  static String get apiUrl => '$baseUrl$apiPrefix';

  /// Показывать URL API на welcome-экране (в demo-сборках с --dart-define).
  static bool get showDebugBanner => _envBaseUrl.isNotEmpty;
}
