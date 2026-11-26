import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../app/localization/app_localizations.dart';
import '../../app/localization/locale_provider.dart';
import '../../app/theme/app_theme.dart';

class LanguagePicker extends ConsumerWidget {
  const LanguagePicker({super.key, this.light = false});

  final bool light;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final locale = ref.watch(localeProvider);
    final l10n = AppLocalizations.of(context);
    final foreground = light ? Colors.white : TalivaColors.forest;
    return PopupMenuButton<String>(
      tooltip: l10n.text('language'),
      onSelected: (code) =>
          ref.read(localeProvider.notifier).state = Locale(code),
      itemBuilder: (context) => [
        PopupMenuItem(value: 'en', child: Text(l10n.text('english'))),
        PopupMenuItem(value: 'sw', child: Text(l10n.text('swahili'))),
      ],
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
        decoration: BoxDecoration(
          color: light ? Colors.white.withValues(alpha: 0.14) : Colors.white,
          borderRadius: BorderRadius.circular(24),
          border: Border.all(
            color: light ? Colors.white24 : TalivaColors.border,
          ),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.language_rounded, size: 17, color: foreground),
            const SizedBox(width: 6),
            Text(
              locale.languageCode.toUpperCase(),
              style: TextStyle(color: foreground, fontWeight: FontWeight.w700),
            ),
            const SizedBox(width: 3),
            Icon(Icons.expand_more_rounded, size: 18, color: foreground),
          ],
        ),
      ),
    );
  }
}
