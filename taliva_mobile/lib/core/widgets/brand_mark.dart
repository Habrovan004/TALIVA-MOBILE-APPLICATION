import 'package:flutter/material.dart';

import '../../app/theme/app_theme.dart';

class BrandMark extends StatelessWidget {
  const BrandMark({super.key, this.compact = false, this.light = false});

  final bool compact;
  final bool light;

  @override
  Widget build(BuildContext context) {
    final textColor = light ? Colors.white : TalivaColors.forest;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: compact ? 34 : 42,
          height: compact ? 34 : 42,
          decoration: BoxDecoration(
            color: light
                ? Colors.white.withValues(alpha: 0.15)
                : TalivaColors.forest,
            borderRadius: BorderRadius.circular(13),
          ),
          child: Icon(
            Icons.explore_rounded,
            size: compact ? 22 : 27,
            color: Colors.white,
          ),
        ),
        const SizedBox(width: 10),
        Text(
          'TALIVA',
          style: TextStyle(
            color: textColor,
            fontSize: compact ? 17 : 21,
            fontWeight: FontWeight.w900,
            letterSpacing: 2.1,
          ),
        ),
      ],
    );
  }
}
