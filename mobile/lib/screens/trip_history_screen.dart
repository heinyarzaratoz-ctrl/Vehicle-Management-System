import "package:flutter/material.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../providers/trip_provider.dart";
import "../widgets/section_card.dart";

class TripHistoryScreen extends StatelessWidget {
  const TripHistoryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<TripProvider>();
    final formatter = DateFormat("dd MMM yyyy, HH:mm");
    final trips = provider.trips.where((trip) => trip.status == "completed").toList();

    return RefreshIndicator(
      onRefresh: provider.refresh,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(12, 10, 12, 12),
        children: [
          const Text("Trip history", style: TextStyle(fontSize: 24, fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          const Text("Completed trips and final odometer records.", style: TextStyle(fontSize: 13)),
          const SizedBox(height: 10),
          if (trips.isEmpty)
            const Text("No completed trips yet.")
          else
            for (final trip in trips) ...[
              SectionCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (provider.taskForTrip(trip.taskId) case final task?)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 6),
                        child: Text(task.title, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
                      ),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text("Trip #${trip.id}", style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700)),
                        Chip(label: Text(trip.status)),
                      ],
                    ),
                    const SizedBox(height: 6),
                    if (provider.taskForTrip(trip.taskId) case final task?) ...[
                      Text("Route: ${task.originName} -> ${task.destinationName}", style: Theme.of(context).textTheme.bodySmall),
                      if (task.scheduledAt != null)
                        Text(
                          "Scheduled: ${formatter.format(DateTime.parse(task.scheduledAt!).toLocal())}",
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      const SizedBox(height: 4),
                    ],
                    Text("Stop progress: ${trip.currentStopOrder} / ${trip.totalStops}", style: Theme.of(context).textTheme.bodySmall),
                    Text("Actual distance: ${trip.actualDistanceKm.toStringAsFixed(2)} km", style: Theme.of(context).textTheme.bodySmall),
                    Text("Verified distance: ${trip.verifiedDistanceKm?.toStringAsFixed(2) ?? "-"} km", style: Theme.of(context).textTheme.bodySmall),
                    Text("Final odometer: ${trip.endKilo?.toStringAsFixed(1) ?? "-"} km", style: Theme.of(context).textTheme.bodySmall),
                    if (trip.completionAttachmentName != null)
                      Text(
                        "Attachment: ${trip.completionAttachmentName} (${_attachmentSize(trip.completionAttachmentSizeBytes)})",
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    Text("Deviation: ${trip.deviationPercent.toStringAsFixed(2)}%", style: Theme.of(context).textTheme.bodySmall),
                    if (trip.startedAt != null)
                      Text("Started: ${formatter.format(DateTime.parse(trip.startedAt!).toLocal())}", style: Theme.of(context).textTheme.bodySmall),
                    if (trip.completedAt != null)
                      Text("Completed: ${formatter.format(DateTime.parse(trip.completedAt!).toLocal())}", style: Theme.of(context).textTheme.bodySmall),
                  ],
                ),
              ),
              const SizedBox(height: 10),
            ],
        ],
      ),
    );
  }

  String _attachmentSize(int? sizeBytes) {
    if (sizeBytes == null) {
      return "-";
    }
    return "${(sizeBytes / (1024 * 1024)).toStringAsFixed(2)} MB";
  }
}
