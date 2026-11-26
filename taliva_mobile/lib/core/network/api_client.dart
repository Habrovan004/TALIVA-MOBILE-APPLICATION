import 'package:dio/dio.dart';

import '../constants/app_config.dart';
import '../storage/token_storage.dart';

class ApiClient {
  ApiClient(this._tokens)
      : dio = Dio(
          BaseOptions(
            baseUrl: AppConfig.apiBaseUrl,
            connectTimeout: const Duration(seconds: 15),
            receiveTimeout: const Duration(seconds: 20),
            headers: const {'Accept': 'application/json'},
          ),
        ) {
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final access = await _tokens.readAccessToken();
          if (access != null && access.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $access';
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          final request = error.requestOptions;
          final refresh = await _tokens.readRefreshToken();
          final isAuthRoute = request.path.contains('auth/mobile/token');
          if (error.response?.statusCode != 401 ||
              refresh == null ||
              isAuthRoute ||
              request.extra['retriedAfterRefresh'] == true) {
            handler.next(error);
            return;
          }

          try {
            final refreshResponse = await Dio(
              BaseOptions(
                baseUrl: AppConfig.apiBaseUrl,
                connectTimeout: const Duration(seconds: 15),
              ),
            ).post<Map<String, dynamic>>(
              'auth/mobile/token/refresh/',
              data: {'refresh': refresh},
            );
            final access = refreshResponse.data?['access'];
            final rotatedRefresh = refreshResponse.data?['refresh'];
            if (access is! String || access.isEmpty) {
              await _tokens.clear();
              handler.next(error);
              return;
            }

            await _tokens.writeAccessToken(access);
            if (rotatedRefresh is String && rotatedRefresh.isNotEmpty) {
              await _tokens.writeTokens(
                access: access,
                refresh: rotatedRefresh,
              );
            }
            request
              ..headers['Authorization'] = 'Bearer $access'
              ..extra['retriedAfterRefresh'] = true;
            handler.resolve(await dio.fetch<dynamic>(request));
          } on DioException {
            await _tokens.clear();
            handler.next(error);
          }
        },
      ),
    );
  }

  final TokenStorage _tokens;
  final Dio dio;
}
