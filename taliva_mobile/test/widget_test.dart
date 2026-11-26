import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:taliva_mobile/app/app.dart';
import 'package:taliva_mobile/app/localization/locale_provider.dart';
import 'package:taliva_mobile/app/router/app_router.dart';
import 'package:taliva_mobile/core/network/api_client.dart';
import 'package:taliva_mobile/core/network/api_failure.dart';
import 'package:taliva_mobile/core/storage/token_storage.dart';
import 'package:taliva_mobile/features/authentication/application/auth_controller.dart';
import 'package:taliva_mobile/features/authentication/data/auth_repository.dart';
import 'package:taliva_mobile/features/authentication/presentation/registration_screen.dart';
import 'package:taliva_mobile/features/onboarding/presentation/onboarding_screen.dart';

void main() {
  void usePortraitViewport(
    WidgetTester tester, {
    double width = 390,
    double height = 844,
  }) {
    tester.view.physicalSize = Size(width, height);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
  }

  Future<void> pumpRouteTransition(WidgetTester tester) async {
    // Welcome and destination screens load remote sample images. Their loading
    // indicators may animate indefinitely in widget tests, so advance the
    // router's transition explicitly instead of waiting for all animations.
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
  }

  testWidgets('splash transitions to the bilingual welcome experience', (
    tester,
  ) async {
    usePortraitViewport(tester);
    await tester.pumpWidget(const ProviderScope(child: TalivaApp()));
    expect(find.text('TALIVA'), findsOneWidget);

    await tester.pump(const Duration(milliseconds: 1200));
    await pumpRouteTransition(tester);
    expect(find.text('Tanzania,\nyour way.'), findsOneWidget);
    expect(find.text('Sign in'), findsOneWidget);
    expect(find.text('Create account'), findsOneWidget);

    await tester.tap(find.text('Take a quick tour'));
    await pumpRouteTransition(tester);
    expect(find.text('Find your kind of wild'), findsOneWidget);
    expect(tester.takeException(), isNull);
    await tester.tap(find.text('Skip'));
    await pumpRouteTransition(tester);
    expect(find.text('Sample inspiration'), findsOneWidget);
  });

  testWidgets('onboarding fits a compact Swahili Android viewport', (
    tester,
  ) async {
    usePortraitViewport(tester, width: 320, height: 600);
    final router = GoRouter(
      initialLocation: '/onboarding',
      routes: [
        GoRoute(
          path: '/onboarding',
          builder: (context, state) => const OnboardingScreen(),
        ),
      ],
    );
    addTearDown(router.dispose);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          appRouterProvider.overrideWithValue(router),
          localeProvider.overrideWith((ref) => const Locale('sw')),
        ],
        child: const TalivaApp(),
      ),
    );
    await tester.pump();

    expect(find.text('Chagua safari yako'), findsOneWidget);
    expect(find.text('Ruka'), findsOneWidget);
    expect(find.text('Endelea'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('registration validates required fields before submission', (
    tester,
  ) async {
    usePortraitViewport(tester, width: 320, height: 720);
    final repository = _FakeAuthRepository();
    await _pumpRegistration(tester, repository);

    await _submitRegistration(tester);

    expect(find.text('Enter your name.'), findsOneWidget);
    expect(find.text('Enter a valid email address.'), findsOneWidget);
    expect(find.text('Enter your phone number.'), findsOneWidget);
    expect(find.text('Use at least 8 characters.'), findsOneWidget);
    expect(find.text('Confirm your password.'), findsOneWidget);
    expect(find.text('Passwords do not match.'), findsNothing);
    expect(find.text('Please accept the terms to continue.'), findsOneWidget);
    expect(find.text('Already have an account?'), findsOneWidget);
    expect(find.text('Sign in'), findsOneWidget);
    expect(repository.registerCalls, 0);
    expect(tester.takeException(), isNull);
  });

  testWidgets('registration sign-in row fits narrow Swahili layouts', (
    tester,
  ) async {
    usePortraitViewport(tester, width: 320, height: 720);
    await _pumpRegistration(
      tester,
      _FakeAuthRepository(),
      locale: const Locale('sw'),
    );

    expect(find.text('Una akaunti tayari?'), findsOneWidget);
    expect(find.text('Ingia'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('registration compares and accepts matching passwords', (
    tester,
  ) async {
    usePortraitViewport(tester);
    final repository = _FakeAuthRepository();
    await _pumpRegistration(tester, repository);

    await tester.enterText(
      find.byKey(const ValueKey('registration-name')),
      'Asha Mushi',
    );
    await tester.enterText(
      find.byKey(const ValueKey('registration-email')),
      'asha@example.com',
    );
    await tester.enterText(
      find.byKey(const ValueKey('registration-phone')),
      '+255712345678',
    );
    await tester.enterText(
      find.byKey(const ValueKey('registration-password')),
      'Tanzania123',
    );
    await tester.enterText(
      find.byKey(const ValueKey('registration-confirm-password')),
      'Tanzania321',
    );
    await _acceptTerms(tester);

    await _submitRegistration(tester);
    expect(find.text('Passwords do not match.'), findsOneWidget);
    expect(repository.registerCalls, 0);

    await tester.enterText(
      find.byKey(const ValueKey('registration-confirm-password')),
      'Tanzania123',
    );
    await _submitRegistration(tester);

    expect(find.text('Passwords do not match.'), findsNothing);
    expect(repository.registerCalls, 1);
    expect(find.byType(AlertDialog), findsOneWidget);
    expect(
      find.descendant(
        of: find.byType(AlertDialog),
        matching: find.text('Fake registration accepted.'),
      ),
      findsOneWidget,
    );
    expect(find.text('Fake registration accepted.'), findsOneWidget);
  });

  testWidgets('registration displays backend field validation details', (
    tester,
  ) async {
    usePortraitViewport(tester);
    final repository = _FakeAuthRepository(
      registerFailure: const ApiFailure(
        'Email: An account with this email already exists.',
        code: 'validation_error',
        statusCode: 400,
      ),
    );
    await _pumpRegistration(tester, repository);
    await tester.enterText(
      find.byKey(const ValueKey('registration-name')),
      'Asha Mushi',
    );
    await tester.enterText(
      find.byKey(const ValueKey('registration-email')),
      'asha@example.com',
    );
    await tester.enterText(
      find.byKey(const ValueKey('registration-phone')),
      '+255712345678',
    );
    await tester.enterText(
      find.byKey(const ValueKey('registration-password')),
      'Strong-Taliva-123!',
    );
    await tester.enterText(
      find.byKey(const ValueKey('registration-confirm-password')),
      'Strong-Taliva-123!',
    );
    await _acceptTerms(tester);
    await _submitRegistration(tester);

    expect(
      find.text('Email: An account with this email already exists.'),
      findsOneWidget,
    );
    expect(repository.registerCalls, 1);
    expect(tester.takeException(), isNull);
  });
}

Future<void> _pumpRegistration(
  WidgetTester tester,
  _FakeAuthRepository repository, {
  Locale locale = const Locale('en'),
}) async {
  final router = GoRouter(
    initialLocation: '/register',
    routes: [
      GoRoute(
        path: '/register',
        builder: (context, state) => const RegistrationScreen(),
      ),
      GoRoute(
        path: '/login',
        builder: (context, state) =>
            const Scaffold(body: Text('Sign in route')),
      ),
    ],
  );
  addTearDown(router.dispose);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        appRouterProvider.overrideWithValue(router),
        authRepositoryProvider.overrideWithValue(repository),
        localeProvider.overrideWith((ref) => locale),
      ],
      child: const TalivaApp(),
    ),
  );
  await tester.pumpAndSettle();
}

Future<void> _submitRegistration(WidgetTester tester) async {
  final submit = find.widgetWithText(ElevatedButton, 'Create account');
  await tester.ensureVisible(submit);
  await tester.tap(submit);
  await tester.pumpAndSettle();
}

Future<void> _acceptTerms(WidgetTester tester) async {
  final terms = find.byType(CheckboxListTile);
  await tester.ensureVisible(terms);
  await tester.tap(terms);
  await tester.pumpAndSettle();
}

class _FakeAuthRepository extends AuthRepository {
  _FakeAuthRepository({this.registerFailure})
      : super(ApiClient(TokenStorage()), TokenStorage());

  final Object? registerFailure;

  var registerCalls = 0;

  @override
  Future<String> register(
      {required String email, required String password}) async {
    registerCalls++;
    final failure = registerFailure;
    if (failure != null) throw failure;
    return 'Fake registration accepted.';
  }
}
