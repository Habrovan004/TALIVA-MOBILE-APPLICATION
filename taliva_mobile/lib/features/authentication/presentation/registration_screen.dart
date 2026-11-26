import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/localization/app_localizations.dart';
import '../../../core/widgets/brand_mark.dart';
import '../../../core/widgets/primary_button.dart';
import '../application/auth_controller.dart';

class RegistrationScreen extends ConsumerStatefulWidget {
  const RegistrationScreen({super.key});

  @override
  ConsumerState<RegistrationScreen> createState() => _RegistrationScreenState();
}

class _RegistrationScreenState extends ConsumerState<RegistrationScreen> {
  final _formKey = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _phone = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  bool _accepted = false;

  @override
  void dispose() {
    _name.dispose();
    _email.dispose();
    _phone.dispose();
    _password.dispose();
    _confirm.dispose();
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
            child: Form(
              key: _formKey,
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(24, 8, 24, 32),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const BrandMark(),
                    const SizedBox(height: 28),
                    Text(
                      l.text('createAccount'),
                      style: Theme.of(context).textTheme.headlineMedium,
                    ),
                    const SizedBox(height: 20),
                    TextFormField(
                      key: const ValueKey('registration-name'),
                      controller: _name,
                      textCapitalization: TextCapitalization.words,
                      decoration:
                          InputDecoration(labelText: l.text('fullName')),
                      validator: (v) => v == null || v.trim().isEmpty
                          ? l.text('nameRequired')
                          : null,
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      key: const ValueKey('registration-email'),
                      controller: _email,
                      keyboardType: TextInputType.emailAddress,
                      decoration: InputDecoration(labelText: l.text('email')),
                      validator: (v) => v != null &&
                              RegExp(
                                r'^[^@\s]+@[^@\s]+\.[^@\s]+$',
                              ).hasMatch(v.trim())
                          ? null
                          : l.text('emailInvalid'),
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      key: const ValueKey('registration-phone'),
                      controller: _phone,
                      keyboardType: TextInputType.phone,
                      decoration: InputDecoration(labelText: l.text('phone')),
                      validator: (v) => v == null || v.trim().length < 7
                          ? l.text('phoneRequired')
                          : null,
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      key: const ValueKey('registration-password'),
                      controller: _password,
                      obscureText: true,
                      decoration:
                          InputDecoration(labelText: l.text('password')),
                      validator: (v) => v != null && v.length >= 8
                          ? null
                          : l.text('passwordShort'),
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      key: const ValueKey('registration-confirm-password'),
                      controller: _confirm,
                      obscureText: true,
                      decoration: InputDecoration(
                        labelText: l.text('confirmPassword'),
                      ),
                      validator: (v) {
                        if (v == null || v.isEmpty) {
                          return l.text('confirmPasswordRequired');
                        }
                        if (v != _password.text) {
                          return l.text('passwordMismatch');
                        }
                        return null;
                      },
                    ),
                    CheckboxListTile(
                      contentPadding: EdgeInsets.zero,
                      value: _accepted,
                      onChanged: (v) => setState(() => _accepted = v ?? false),
                      title: Text(l.text('termsAccept')),
                    ),
                    if (!_accepted)
                      Text(
                        l.text('termsRequired'),
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(
                              color: Theme.of(context).colorScheme.error,
                            ),
                      ),
                    const SizedBox(height: 8),
                    Text(
                      l.text('registrationFieldsNote'),
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      l.text('networkNote'),
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    if (auth.notice != null)
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 10),
                        child: Text(auth.notice!),
                      ),
                    const SizedBox(height: 16),
                    PrimaryButton(
                      label: l.text('createAccount'),
                      isLoading: auth.isBusy,
                      onPressed: () async {
                        if (!_formKey.currentState!.validate() || !_accepted) {
                          return;
                        }
                        try {
                          final message = await ref
                              .read(authControllerProvider.notifier)
                              .register(
                                email: _email.text,
                                password: _password.text,
                              );
                          if (context.mounted) {
                            await showDialog<void>(
                              context: context,
                              builder: (context) => AlertDialog(
                                title: Text(l.text('createAccount')),
                                content: Text(message),
                                actions: [
                                  TextButton(
                                    onPressed: () => Navigator.pop(context),
                                    child: const Text('OK'),
                                  ),
                                ],
                              ),
                            );
                          }
                          if (context.mounted) context.go('/login');
                        } catch (_) {}
                      },
                    ),
                    Wrap(
                      alignment: WrapAlignment.center,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      spacing: 4,
                      children: [
                        Text(l.text('alreadyAccount')),
                        TextButton(
                          onPressed: () => context.go('/login'),
                          child: Text(l.text('signIn')),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
