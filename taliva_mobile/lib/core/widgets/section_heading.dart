import 'package:flutter/material.dart';

import '../../app/theme/app_theme.dart';

class SectionHeading extends StatelessWidget {
  const SectionHeading({required this.title, super.key, this.action});

  final String title;
  final String? action;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.end,
      children: [
        Expanded(
          child: Text(title, style: Theme.of(context).textTheme.titleLarge),
        ),
        if (action != null)
          Text(
            action!,
            style: const TextStyle(
              color: TalivaColors.forest,
              fontWeight: FontWeight.w700,
            ),
          ),
      ],
    );
  }
}
