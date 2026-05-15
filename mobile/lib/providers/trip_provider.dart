import "dart:async";

import "package:flutter/foundation.dart";
import "package:geolocator/geolocator.dart";

import "../models/task.dart";
import "../models/trip.dart";
import "../models/attachment_file.dart";
import "../services/api_service.dart";
import "../services/gps_queue_service.dart";
import "../services/notification_service.dart";
import "../services/tracking_service.dart";

class TripProvider extends ChangeNotifier {
  TripProvider(this._apiService, this._notificationService)
      : _trackingService = TrackingService(_apiService, GpsQueueService()) {
    _trackingService.onPositionChanged = (_) => notifyListeners();
  }

  final ApiService _apiService;
  final NotificationService _notificationService;
  final TrackingService _trackingService;
  Timer? _refreshTimer;

  List<TaskModel> tasks = [];
  List<TripModel> trips = [];
  bool isBusy = false;
  String? actionMessage;
  List<String> notifications = [];
  int unreadNotificationCount = 0;
  int _notificationVersion = 0;
  bool _hasCompletedInitialRefresh = false;

  int get notificationVersion => _notificationVersion;
  String? get latestNotification => notifications.isNotEmpty ? notifications.first : null;
  Position? get latestTrackingPosition => _trackingService.latestPosition;

  Future<void> refresh() async {
    isBusy = true;
    notifyListeners();
    try {
      final previousTasks = List<TaskModel>.from(tasks);
      final previousTaskIds = previousTasks.map((task) => task.id).toSet();
      final shouldDetectNewAssignments = _hasCompletedInitialRefresh;
      final taskResponse = await _apiService.getTasks();
      final tripResponse = await _apiService.getTrips();
      tasks = taskResponse.map((item) => TaskModel.fromJson(item as Map<String, dynamic>)).toList();
      trips = tripResponse.map((item) => TripModel.fromJson(item as Map<String, dynamic>)).toList();
      final newAssignments = tasks.where((task) => !previousTaskIds.contains(task.id)).toList();
      if (shouldDetectNewAssignments && newAssignments.isNotEmpty) {
        for (final task in newAssignments.reversed) {
          notifications.insert(0, "New assigned trip: ${task.title}");
        }
        unreadNotificationCount += newAssignments.length;
        _notificationVersion += 1;
      }
      await _notificationService.syncTaskNotifications(
        previousTasks: shouldDetectNewAssignments ? previousTasks : tasks,
        currentTasks: tasks,
      );
      _hasCompletedInitialRefresh = true;
    } finally {
      isBusy = false;
      notifyListeners();
    }
  }

  void startMonitoring() {
    _refreshTimer?.cancel();
    _refreshTimer = Timer.periodic(const Duration(seconds: 15), (_) {
      refresh();
    });
  }

  void stopMonitoring() {
    _refreshTimer?.cancel();
    _refreshTimer = null;
  }

  void clearActionMessage() {
    actionMessage = null;
    notifyListeners();
  }

  void markNotificationsRead() {
    unreadNotificationCount = 0;
    notifyListeners();
  }

  TripModel? tripForTask(int taskId) {
    for (final trip in trips) {
      if (trip.taskId == taskId) {
        return trip;
      }
    }
    return null;
  }

  TaskModel? taskForTrip(int taskId) {
    for (final task in tasks) {
      if (task.id == taskId) {
        return task;
      }
    }
    return null;
  }

  Future<void> startTrip(TripModel trip, {required double latitude, required double longitude, double? odometerKm}) async {
    actionMessage = null;
    final response = await _apiService.tripAction(trip.id, "start", latitude, longitude, odometerKm);
    _replaceTrip(TripModel.fromJson(response));
    await refresh();
    unawaited(loadTripDetail(trip.id).catchError((_) {}));
    try {
      await _trackingService.start(trip.id);
      actionMessage = "Trip started and GPS tracking is active.";
    } catch (error) {
      actionMessage = "Trip started, but GPS tracking could not start. Check location permission.";
    }
    notifyListeners();
  }

  Future<void> loadTripDetail(int tripId) async {
    final response = await _apiService.getTripDetail(tripId);
    _replaceTrip(TripModel.fromJson(response));
    notifyListeners();
  }

  Future<void> arriveTrip(TripModel trip, {required double latitude, required double longitude, double? odometerKm}) async {
    actionMessage = null;
    await _apiService.tripAction(trip.id, "arrive", latitude, longitude, odometerKm);
    await refresh();
    actionMessage = "Stop arrival saved.";
    notifyListeners();
  }

  Future<void> arriveTripStop(
    TripModel trip,
    TaskStopModel stop, {
    required double latitude,
    required double longitude,
    double? odometerKm,
  }) async {
    actionMessage = null;
    final response = await _apiService.arriveTripStop(
      trip.id,
      stop.id,
      latitude: latitude,
      longitude: longitude,
      odometerKm: odometerKm,
    );
    final updatedTrip = TripModel.fromJson(response);
    _replaceTrip(updatedTrip);
    _markStopArrived(updatedTrip.taskId, stop.id);
    actionMessage = "Arrival saved for ${stop.name}.";
    notifyListeners();
    unawaited(refresh());
  }

  void _replaceTrip(TripModel updatedTrip) {
    trips = [
      for (final item in trips) item.id == updatedTrip.id ? updatedTrip : item,
    ];
  }

  void _markStopArrived(int taskId, int stopId) {
    final now = DateTime.now().toIso8601String();
    tasks = [
      for (final task in tasks)
        if (task.id == taskId)
          task.copyWith(
            status: "in_progress",
            stops: [
              for (final stop in task.stops)
                stop.id == stopId
                    ? stop.copyWith(
                        completedAt: now,
                        actualArrivalOrder: _nextArrivalOrder(task),
                      )
                    : stop,
            ],
          )
        else
          task,
    ];
  }

  int _nextArrivalOrder(TaskModel task) {
    final completedOrders = task.stops
        .map((stop) => stop.actualArrivalOrder ?? 0)
        .where((order) => order > 0);
    return completedOrders.isEmpty ? 1 : completedOrders.reduce((a, b) => a > b ? a : b) + 1;
  }

  Future<void> completeTrip(
    TripModel trip, {
    required double latitude,
    required double longitude,
    required double odometerKm,
    required AttachmentFile attachment,
  }) async {
    actionMessage = null;
    await _apiService.completeTripSubmission(
      trip.id,
      latitude: latitude,
      longitude: longitude,
      odometerKm: odometerKm,
      attachment: attachment,
    );
    try {
      await _trackingService.stop();
    } catch (_) {
      // Ignore tracker shutdown failures so trip completion still reaches the UI.
    }
    await refresh();
    actionMessage = "Trip completed.";
    notifyListeners();
  }
}
