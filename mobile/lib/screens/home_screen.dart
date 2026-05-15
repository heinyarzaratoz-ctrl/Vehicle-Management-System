import "package:flutter/material.dart";
import "package:provider/provider.dart";

import "../providers/auth_provider.dart";
import "../providers/trip_provider.dart";
import "../providers/vehicle_request_provider.dart";
import "dashboard_screen.dart";
import "requestor_home_screen.dart";
import "tasks_screen.dart";
import "trip_history_screen.dart";

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> with WidgetsBindingObserver {
  int _currentIndex = 0;
  TripProvider? _tripProvider;
  int _lastNotificationVersion = 0;
  bool _dialogOpen = false;

  Future<void> _openNotifications() async {
    final provider = context.read<TripProvider>();
    provider.markNotificationsRead();
    await showModalBottomSheet<void>(
      context: context,
      builder: (context) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text("Notifications",
                  style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
              const SizedBox(height: 10),
              const Text(
                  "Assignment and reminder alerts are synced automatically while the app is active."),
              const SizedBox(height: 12),
              if (provider.notifications.isEmpty)
                const Text("No new notification message right now.")
              else
                ...provider.notifications.take(8).map(
                      (message) => Padding(
                        padding: const EdgeInsets.only(bottom: 10),
                        child: Text(message),
                      ),
                    ),
              const SizedBox(height: 16),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: () async {
                    Navigator.of(context).pop();
                    await provider.refresh();
                    if (!mounted) return;
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(
                          content: Text("Notification sync refreshed.")),
                    );
                  },
                  child: const Text("Refresh notifications"),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final auth = context.read<AuthProvider>();
      if (auth.role == "requestor") {
        return;
      }
      final provider = context.read<TripProvider>();
      _tripProvider = provider;
      provider.addListener(_handleProviderUpdate);
      provider.refresh();
      provider.startMonitoring();
    });
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _tripProvider?.removeListener(_handleProviderUpdate);
    _tripProvider?.stopMonitoring();
    super.dispose();
  }

  void _handleProviderUpdate() {
    final provider = _tripProvider;
    if (provider == null || !mounted) {
      return;
    }
    if (provider.notificationVersion != _lastNotificationVersion &&
        provider.latestNotification != null) {
      _lastNotificationVersion = provider.notificationVersion;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(provider.latestNotification!)),
      );
      if (!_dialogOpen) {
        _dialogOpen = true;
        showDialog<void>(
          context: context,
          builder: (context) => AlertDialog(
            title: const Text("New assigned trip"),
            content: Text(provider.latestNotification!),
            actions: [
              TextButton(
                onPressed: () {
                  Navigator.of(context).pop();
                  provider.markNotificationsRead();
                },
                child: const Text("Dismiss"),
              ),
              FilledButton(
                onPressed: () {
                  Navigator.of(context).pop();
                  provider.markNotificationsRead();
                  setState(() => _currentIndex = 1);
                },
                child: const Text("Open tasks"),
              ),
            ],
          ),
        ).whenComplete(() {
          _dialogOpen = false;
        });
      }
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      if (context.read<AuthProvider>().role == "requestor") {
        context.read<VehicleRequestProvider>().refresh();
      } else {
        _tripProvider?.refresh();
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final isRequestor = auth.role == "requestor";
    final pages = isRequestor
        ? [
            const RequestorHomeScreen(),
          ]
        : [
      const DashboardScreen(),
      const TasksScreen(),
      const TripHistoryScreen(),
    ];
    final safeIndex = _currentIndex >= pages.length ? 0 : _currentIndex;

    return Scaffold(
      appBar: AppBar(
        title: Text(isRequestor ? "VMS Requestor" : "VMS Driver"),
        titleSpacing: 20,
        actions: [
          if (!isRequestor)
            Consumer<TripProvider>(
              builder: (context, provider, _) => Stack(
                clipBehavior: Clip.none,
                children: [
                  IconButton(
                    onPressed: _openNotifications,
                    icon: const Icon(Icons.notifications_none_outlined),
                    tooltip: "Notifications",
                  ),
                  if (provider.unreadNotificationCount > 0)
                    Positioned(
                      right: 6,
                      top: 6,
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 6, vertical: 2),
                        decoration: const BoxDecoration(
                          color: Color(0xFF3FA9F5),
                          shape: BoxShape.rectangle,
                          borderRadius: BorderRadius.all(Radius.circular(999)),
                        ),
                        child: Text(
                          provider.unreadNotificationCount > 9
                              ? "9+"
                              : "${provider.unreadNotificationCount}",
                          style: const TextStyle(
                              color: Colors.white,
                              fontSize: 11,
                              fontWeight: FontWeight.w700),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          IconButton(
            onPressed: () => _showProfileSheet(context),
            icon: const Icon(Icons.account_circle_outlined),
            tooltip: "Profile",
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: SafeArea(
        child: pages[safeIndex],
      ),
      bottomNavigationBar: isRequestor
          ? null
          : NavigationBar(
              selectedIndex: safeIndex,
              onDestinationSelected: (index) => setState(() => _currentIndex = index),
              destinations: const [
                NavigationDestination(icon: Icon(Icons.space_dashboard_outlined), label: "Home"),
                NavigationDestination(icon: Icon(Icons.assignment_outlined), label: "Tasks"),
                NavigationDestination(icon: Icon(Icons.route_outlined), label: "History"),
              ],
            ),
    );
  }

  Future<void> _showProfileSheet(BuildContext context) async {
    final auth = context.read<AuthProvider>();
    await showModalBottomSheet<void>(
      context: context,
      builder: (context) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text("Profile", style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
              const SizedBox(height: 8),
              Text(auth.email ?? "Driver"),
              const SizedBox(height: 16),
              SizedBox(
                width: double.infinity,
                child: OutlinedButton.icon(
                  onPressed: () {
                    Navigator.of(context).pop();
                    context.read<AuthProvider>().logout();
                  },
                  icon: const Icon(Icons.logout_rounded),
                  label: const Text("Sign out"),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
