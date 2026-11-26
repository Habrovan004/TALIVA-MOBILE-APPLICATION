import 'package:dio/dio.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/api_failure.dart';
import '../../../core/storage/token_storage.dart';

class AuthRepository {
  AuthRepository(this._client, this._tokens);

  final ApiClient _client;
  final TokenStorage _tokens;

  Future<void> signIn({required String email, required String password}) async {
    try {
      final response = await _client.dio.post<Map<String, dynamic>>(
        'auth/mobile/token/',
        data: {'email': email.trim(), 'password': password},
      );
      final access = response.data?['access'];
      final refresh = response.data?['refresh'];
      if (access is! String || refresh is! String) {
        throw const ApiFailure(
          'The server returned an incomplete sign-in response.',
        );
      }
      await _tokens.writeTokens(access: access, refresh: refresh);
    } on DioException catch (error) {
      throw ApiFailure.fromDio(error);
    }
  }

  Future<String> register({
    required String email,
    required String password,
  }) async {
    try {
      final response = await _client.dio.post<Map<String, dynamic>>(
        'auth/register/',
        data: {'email': email.trim(), 'password': password},
      );
      return response.data?['message'] as String? ??
          'Account created. Check email to activate your account.';
    } on DioException catch (error) {
      throw ApiFailure.fromDio(error);
    }
  }

  Future<String> requestPasswordReset(String email) async {
    try {
      final response = await _client.dio.post<Map<String, dynamic>>(
        'auth/password-reset/',
        data: {'email': email.trim()},
      );
      return response.data?['message'] as String? ??
          'If an active account matches that email, reset instructions were sent.';
    } on DioException catch (error) {
      throw ApiFailure.fromDio(error);
    }
  }

  Future<void> signOut() async {
    final refresh = await _tokens.readRefreshToken();
    try {
      if (refresh != null) {
        await _client.dio.post<void>(
          'auth/mobile/token/logout/',
          data: {'refresh': refresh},
        );
      }
    } on DioException {
      // Local logout still succeeds if the network is unavailable.
    } finally {
      await _tokens.clear();
    }
  }
}
