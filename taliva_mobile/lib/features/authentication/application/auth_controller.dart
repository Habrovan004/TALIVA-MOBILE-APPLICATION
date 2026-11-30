import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/api_failure.dart';
import '../../../core/storage/token_storage.dart';
import '../data/auth_repository.dart';

final tokenStorageProvider = Provider<TokenStorage>((ref) => TokenStorage());

final apiClientProvider = Provider<ApiClient>(
  (ref) => ApiClient(ref.watch(tokenStorageProvider)),
);

final authRepositoryProvider = Provider<AuthRepository>(
  (ref) => AuthRepository(
    ref.watch(apiClientProvider),
    ref.watch(tokenStorageProvider),
  ),
);

final authControllerProvider = StateNotifierProvider<AuthController, AuthState>(
  (ref) => AuthController(ref.watch(authRepositoryProvider)),
);

class AuthState {
  const AuthState({
    this.isBusy = false,
    this.isAuthenticated = false,
    this.notice,
    this.noticeCode,
  });

  final bool isBusy;
  final bool isAuthenticated;
  final String? notice;
  final String? noticeCode;

  AuthState copyWith({
    bool? isBusy,
    bool? isAuthenticated,
    String? notice,
    String? noticeCode,
    bool clearNotice = false,
  }) {
    return AuthState(
      isBusy: isBusy ?? this.isBusy,
      isAuthenticated: isAuthenticated ?? this.isAuthenticated,
      notice: clearNotice ? null : notice ?? this.notice,
      noticeCode: clearNotice ? null : noticeCode ?? this.noticeCode,
    );
  }
}

class AuthController extends StateNotifier<AuthState> {
  AuthController(this._repository) : super(const AuthState());

  final AuthRepository _repository;

  Future<void> signIn({required String email, required String password}) async {
    state = state.copyWith(isBusy: true, clearNotice: true);
    try {
      await _repository.signIn(email: email, password: password);
      state = state.copyWith(isBusy: false, isAuthenticated: true);
    } catch (error) {
      state = state.copyWith(
        isBusy: false,
        notice: _message(error),
        noticeCode: _code(error),
      );
      rethrow;
    }
  }

  Future<RegistrationResult> register({
    required String email,
    required String password,
  }) async {
    state = state.copyWith(isBusy: true, clearNotice: true);
    try {
      final result = await _repository.register(
        email: email,
        password: password,
      );
      // The registration screen moves to the activation-pending state after
      // the API confirms that account creation completed.
      state = state.copyWith(isBusy: false, clearNotice: true);
      return result;
    } catch (error) {
      state = state.copyWith(
        isBusy: false,
        notice: _message(error),
        noticeCode: _code(error),
      );
      rethrow;
    }
  }

  Future<String> resendActivation(String email) async {
    state = state.copyWith(isBusy: true, clearNotice: true);
    try {
      final message = await _repository.resendActivation(email);
      state = state.copyWith(
        isBusy: false,
        notice: message,
        noticeCode: 'activation_resend_processed',
      );
      return message;
    } catch (error) {
      state = state.copyWith(
        isBusy: false,
        notice: _message(error),
        noticeCode: _code(error),
      );
      rethrow;
    }
  }

  Future<String> activateAccount(String token) async {
    state = state.copyWith(isBusy: true, clearNotice: true);
    try {
      final message = await _repository.activateAccount(token);
      state = state.copyWith(isBusy: false, clearNotice: true);
      return message;
    } catch (error) {
      state = state.copyWith(
        isBusy: false,
        notice: _message(error),
        noticeCode: _code(error),
      );
      rethrow;
    }
  }

  Future<String> requestPasswordReset(String email) async {
    state = state.copyWith(isBusy: true, clearNotice: true);
    try {
      final message = await _repository.requestPasswordReset(email);
      state = state.copyWith(isBusy: false, notice: message);
      return message;
    } catch (error) {
      state = state.copyWith(isBusy: false, notice: _message(error));
      rethrow;
    }
  }

  Future<void> signOut() async {
    await _repository.signOut();
    state = const AuthState();
  }

  String _message(Object error) =>
      error is ApiFailure ? error.message : 'Something went wrong.';

  String? _code(Object error) => error is ApiFailure ? error.code : null;
}
