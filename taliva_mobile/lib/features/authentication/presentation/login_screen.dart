import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/localization/app_localizations.dart';
import '../../../core/widgets/brand_mark.dart';
import '../../../core/widgets/primary_button.dart';
import '../application/auth_controller.dart';
import 'activation_pending_screen.dart';

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _showPassword = false;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final auth = ref.watch(authControllerProvider);
    return Scaffold(
      appBar: AppBar(),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 460),
            child: ListView(
              padding: const EdgeInsets.fromLTRB(24, 12, 24, 32),
              children: [
                const BrandMark(),
                const SizedBox(height: 36),
                Text(
                  l.text('loginTitle'),
                  style: Theme.of(context).textTheme.headlineMedium,
                ),
                const SizedBox(height: 8),
                Text(l.text('loginSubtitle')),
                const SizedBox(height: 28),
                Form(
                  key: _formKey,
                  child: Column(
                    children: [
                      TextFormField(
                        controller: _email,
                        keyboardType: TextInputType.emailAddress,
                        autofillHints: const [AutofillHints.email],
                        decoration: InputDecoration(
                          labelText: l.text('email'),
                          prefixIcon: const Icon(Icons.mail_outline),
                        ),
                        validator: (v) => v != null &&
                                RegExp(
                                  r'^[^@\s]+@[^@\s]+\.[^@\s]+$',
                                ).hasMatch(v.trim())
                            ? null
                            : l.text('emailInvalid'),
                      ),
                      const SizedBox(height: 16),
                      TextFormField(
                        controller: _password,
                        obscureText: !_showPassword,
                        autofillHints: const [AutofillHints.password],
                        decoration: InputDecoration(
                          labelText: l.text('password'),
                          prefixIcon: const Icon(Icons.lock_outline),
                          suffixIcon: IconButton(
                            tooltip: _showPassword
                                ? 'Hide password'
                                : 'Show password',
                            onPressed: () =>
                                setState(() => _showPassword = !_showPassword),
                            icon: Icon(
                              _showPassword
                                  ? Icons.visibility_off
                                  : Icons.visibility,
                            ),
                          ),
                        ),
                        validator: (v) => v == null || v.isEmpty
                            ? l.text('passwordRequired')
                            : null,
                      ),
                    ],
                  ),
                ),
                Align(
                  alignment: Alignment.centerRight,
                  child: TextButton(
                    onPressed: () => context.push('/forgot-password'),
                    child: Text(l.text('forgotPassword')),
                  ),
                ),
                if (auth.notice != null) ...[
                  Text(
                    auth.noticeCode == 'account_inactive'
                        ? l.text('loginActivationNeeded')
                        : auth.notice!,
                    style: TextStyle(
                      color: Theme.of(context).colorScheme.error,
                    ),
                  ),
                  if (auth.noticeCode == 'account_inactive')
                    Align(
                      alignment: Alignment.centerLeft,
                      child: TextButton.icon(
                        onPressed: () => context.go(
                          '/activation-pending',
                          extra: ActivationPendingArguments(
                            email: _email.text.trim(),
                          ),
                        ),
                        icon: const Icon(Icons.mark_email_read_outlined),
                        label: Text(l.text('resendActivation')),
                      ),
                    ),
                  const SizedBox(height: 12),
                ],
                PrimaryButton(
                  label: l.text('signIn'),
                  isLoading: auth.isBusy,
                  onPressed: () async {
                    if (!_formKey.currentState!.validate()) return;
                    try {
                      await ref
                          .read(authControllerProvider.notifier)
                          .signIn(email: _email.text, password: _password.text);
                      if (context.mounted) context.go('/home');
                    } catch (_) {}
                  },
                ),
                const SizedBox(height: 16),
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text(l.text('noAccount')),
                    TextButton(
                      onPressed: () => context.push('/register'),
                      child: Text(l.text('createAccount')),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
