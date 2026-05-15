import "package:flutter/material.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../models/task.dart";
import "../providers/trip_provider.dart";
import "../widgets/assignment_card.dart";
import "../widgets/info_tile.dart";
import "task_detail_screen.dart";

class TasksScreen extends StatelessWidget {
  const TasksScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<TripProvider>();
    final items = provider.tasks.where((task) => task.status == "assigned" || task.status == "in_progress").toList();
    final formatter = DateFormat("dd MMM yyyy, HH:mm");

    if (provider.isBusy && items.isEmpty) {
      return const Center(child: CircularProgressIndicator());
    }

    return RefreshIndicator(
      onRefresh: provider.refresh,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(12, 10, 12, 12),
        children: [
          const Text("Assigned tasks", style: TextStyle(fontSize: 24, fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          const Text("Review active assigned trips and checkpoint progress.", style: TextStyle(fontSize: 13)),
          if (provider.actionMessage != null) ...[
            const SizedBox(height: 8),
            Text(provider.actionMessage!, style: const TextStyle(color: Color(0xFF3FA9F5), fontWeight: FontWeight.w600)),
          ],
          const SizedBox(height: 10),
          if (items.isEmpty)
            const Text("No active assigned trips right now.")
          else
            for (final task in items) ...[
              GestureDetector(
                onTap: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(builder: (_) => TaskDetailScreen(taskId: task.id)),
                  );
                },
                child: AssignmentCard(
                  title: task.title,
                  trailing: Chip(label: Text(task.status)),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      InfoTile(label: "Starting point", value: task.originName),
                      const SizedBox(height: 6),
                      InfoTile(
                        label: "Stop points",
                        value: task.stops.length > 1 ? task.stops.take(task.stops.length - 1).map((stop) => stop.name).join(" -> ") : "-",
                      ),
                      const SizedBox(height: 6),
                      InfoTile(label: "Ending point", value: task.destinationName),
                      const SizedBox(height: 6),
                      InfoTile(
                        label: "Scheduled time",
                        value: _scheduledTime(formatter, task),
                      ),
                      const SizedBox(height: 6),
                      InfoTile(
                        label: "Estimated distance",
                        value: "${_estimatedDistance(provider, task)?.toStringAsFixed(1) ?? "-"} km",
                      ),
                      const SizedBox(height: 8),
                      const Text("Tap to open task detail", style: TextStyle(color: Color(0xFF3FA9F5), fontWeight: FontWeight.w600, fontSize: 13)),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 10),
            ],
        ],
      ),
    );
  }

  double? _estimatedDistance(TripProvider provider, TaskModel task) {
    final trip = provider.tripForTask(task.id);
    return task.estimatedDistanceKm ?? trip?.verifiedDistanceKm;
  }

  String _scheduledTime(DateFormat formatter, TaskModel task) {
    if (task.scheduledAt == null) {
      return "Not scheduled";
    }
    return formatter.format(DateTime.parse(task.scheduledAt!).toLocal());
  }
}
