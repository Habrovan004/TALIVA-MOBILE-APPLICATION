import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/localization/app_localizations.dart';
import '../../../core/widgets/brand_mark.dart';
import '../../../core/widgets/primary_button.dart';
import '../application/auth_controller.dart';

class ActivationPendingArguments {
  const ActivationPendingArguments({
    required this.email,
    this.deliveryFailed = false,
    this.consoleOnly = false,
  });

  final String email;
  final bool deliveryFailed;
  final bool consoleOnly;
}

class ActivationPendingScreen extends ConsumerWidget {
  const ActivationPendingScreen({required this.arguments, super.key});

  final ActivationPendingArguments arguments;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final auth = ref.watch(authControllerProvider);
    final warning = arguments.consoleOnly
        ? l.text('activationConsoleOnly')
        : arguments.deliveryFailed
            ? l.text('activationDeliveryFailed')
            : null;
    final notice = auth.noticeCode == 'activation_resend_processed'
        ? l.text('activationResendProcessed')
        : auth.notice;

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
                Icon(
                  arguments.consoleOnly || arguments.deliveryFailed
                      ? Icons.mark_email_unread_outlined
                      : Icons.mark_email_read_outlined,
                  size: 56,
                  color: Theme.of(context).colorScheme.primary,
                ),
                const SizedBox(height: 20),
                Text(
                  l.text('activationPendingTitle'),
                  style: Theme.of(context).textTheme.headlineMedium,
                ),
                const SizedBox(height: 12),
                Text(l.text('activationPendingBody')),
                const SizedBox(height: 4),
                SelectableText(
                  arguments.email,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 18),
                Text(l.text('activationPendingInstructions')),
                const SizedBox(height: 8),
                Text(l.text('activationSpamHint')),
                if (warning != null) ...[
                  const SizedBox(height: 16),
                  Text(
                    warning,
                    style:
                        TextStyle(color: Theme.of(context).colorScheme.error),
                  ),
                ],
                if (notice != null) ...[
                  const SizedBox(height: 16),
                  Text(
                    notice,
                    style: TextStyle(
                      color: auth.noticeCode == 'activation_resend_processed'
                          ? Theme.of(context).colorScheme.primary
                          : Theme.of(context).colorScheme.error,
                    ),
                  ),
                ],
                const SizedBox(height: 20),
                PrimaryButton(
                  label: l.text('resendActivation'),
                  isLoading: auth.isBusy,
                  onPressed: () async {
                    if (arguments.email.trim().isEmpty) return;
                    try {
                      await ref
                          .read(authControllerProvider.notifier)
                          .resendActivation(arguments.email);
                    } catch (_) {
                      // AuthController exposes a safe, user-facing error.
                    }
                  },
                ),
                TextButton(
                  onPressed: () => context.go('/login'),
                  child: Text(l.text('backToSignIn')),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
