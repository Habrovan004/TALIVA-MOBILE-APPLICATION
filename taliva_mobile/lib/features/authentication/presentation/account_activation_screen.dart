import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/localization/app_localizations.dart';
import '../../../core/network/api_failure.dart';
import '../../../core/widgets/brand_mark.dart';
import '../../../core/widgets/primary_button.dart';
import '../application/auth_controller.dart';

class AccountActivationScreen extends ConsumerStatefulWidget {
  const AccountActivationScreen({required this.token, super.key});

  final String? token;

  @override
  ConsumerState<AccountActivationScreen> createState() =>
      _AccountActivationScreenState();
}

class _AccountActivationScreenState
    extends ConsumerState<AccountActivationScreen> {
  bool _isBusy = true;
  bool _isActivated = false;
  String? _failureCode;
  String? _failureMessage;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _activate());
  }

  Future<void> _activate() async {
    final token = widget.token;
    if (token == null || token.isEmpty) {
      setState(() {
        _isBusy = false;
        _failureCode = 'invalid_or_expired_activation';
      });
      return;
    }

    setState(() {
      _isBusy = true;
      _failureCode = null;
      _failureMessage = null;
    });
    try {
      await ref.read(authControllerProvider.notifier).activateAccount(token);
      if (!mounted) return;
      setState(() {
        _isBusy = false;
        _isActivated = true;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _isBusy = false;
        _failureCode = error is ApiFailure ? error.code : null;
        _failureMessage = error is ApiFailure ? error.message : null;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final isInvalidLink = _failureCode == 'invalid_or_expired_activation' ||
        _failureCode == 'activation_already_used';
    final retryable = !_isBusy && !_isActivated && !isInvalidLink;

    return Scaffold(
      appBar: AppBar(),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 460),
            child: ListView(
              shrinkWrap: true,
              padding: const EdgeInsets.fromLTRB(24, 12, 24, 32),
              children: [
                const BrandMark(),
                const SizedBox(height: 36),
                if (_isBusy) ...[
                  const Center(child: CircularProgressIndicator()),
                  const SizedBox(height: 20),
                  Text(
                    l.text('activationVerifying'),
                    textAlign: TextAlign.center,
                  ),
                ] else ...[
                  Icon(
                    _isActivated
                        ? Icons.verified_outlined
                        : Icons.link_off_outlined,
                    size: 56,
                    color: _isActivated
                        ? Theme.of(context).colorScheme.primary
                        : Theme.of(context).colorScheme.error,
                  ),
                  const SizedBox(height: 20),
                  Text(
                    l.text(_isActivated
                        ? 'activationSuccessTitle'
                        : 'activationFailureTitle'),
                    style: Theme.of(context).textTheme.headlineMedium,
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 12),
                  Text(
                    _isActivated
                        ? l.text('activationSuccessBody')
                        : isInvalidLink
                            ? l.text('activationFailureBody')
                            : _failureMessage ??
                                l.text('activationFailureBody'),
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 24),
                  if (retryable)
                    PrimaryButton(
                      label: l.text('activationRetry'),
                      onPressed: _activate,
                    ),
                  PrimaryButton(
                    label: l.text('backToSignIn'),
                    onPressed: () => context.go('/login'),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
