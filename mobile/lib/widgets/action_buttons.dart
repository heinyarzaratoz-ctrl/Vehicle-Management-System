import "package:flutter/material.dart";

class ActionButtons extends StatelessWidget {
  const ActionButtons({
    super.key,
    required this.primaryLabel,
    this.secondaryLabel,
    this.onPrimaryPressed,
    this.onSecondaryPressed,
    this.primaryBusy = false,
  });

  final String primaryLabel;
  final String? secondaryLabel;
  final VoidCallback? onPrimaryPressed;
  final VoidCallback? onSecondaryPressed;
  final bool primaryBusy;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: FilledButton(
            onPressed: primaryBusy ? null : onPrimaryPressed,
            child: Text(primaryBusy ? "Working..." : primaryLabel),
          ),
        ),
        if (secondaryLabel != null) ...[
          const SizedBox(width: 12),
          Expanded(
            child: OutlinedButton(
              onPressed: onSecondaryPressed,
              child: Text(secondaryLabel!),
            ),
          ),
        ],
      ],
    );
  }
}
