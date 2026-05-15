import "package:flutter/material.dart";
import "package:provider/provider.dart";

import "../providers/trip_provider.dart";
import "../widgets/section_card.dart";

class DashboardScreen extends StatelessWidget {
  const DashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<TripProvider>();
    final openTrips = provider.trips.where((trip) => trip.status != "completed").length;
    final completedTrips = provider.trips.where((trip) => trip.status == "completed").length;

    return RefreshIndicator(
      onRefresh: provider.refresh,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(12, 10, 12, 12),
        children: [
          Text("Driver dashboard", style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          Text("Assigned work, active trips, and sync-ready history.", style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: _MetricTile(label: "Tasks", value: "${provider.tasks.length}"),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _MetricTile(label: "Open", value: "$openTrips"),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _MetricTile(label: "Done", value: "$completedTrips"),
              ),
            ],
          ),
          const SizedBox(height: 10),
          SectionCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text("Workflow", style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w800)),
                const SizedBox(height: 6),
                Text("1. Open Tasks and select the trip.", style: Theme.of(context).textTheme.bodySmall),
                Text("2. Start, Arrive, then Complete.", style: Theme.of(context).textTheme.bodySmall),
                Text("3. Keep location enabled for GPS sync.", style: Theme.of(context).textTheme.bodySmall),
                const SizedBox(height: 8),
                FilledButton.tonal(
                  onPressed: () => provider.refresh(),
                  child: const Text("Refresh data"),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _MetricTile extends StatelessWidget {
  const _MetricTile({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return SectionCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: Theme.of(context).textTheme.labelMedium?.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: 2),
          Text(value, style: Theme.of(context).textTheme.headlineSmall?.copyWith(color: const Color(0xFF3FA9F5), fontWeight: FontWeight.w800)),
        ],
      ),
    );
  }
}
