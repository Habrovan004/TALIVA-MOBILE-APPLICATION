abstract final class AppConfig {
  static const apiBaseUrl = String.fromEnvironment(
    'TALIVA_API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000/api/v1/',
  );

  static const appName = 'TALIVA';
  static const tagline = 'Discover Tanzania. Travel Your Way.';
}
