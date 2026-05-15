import "dart:async";

import "package:flutter/material.dart";
import "package:geolocator/geolocator.dart";
import "package:provider/provider.dart";
import "package:shared_preferences/shared_preferences.dart";

import "providers/auth_provider.dart";
import "providers/trip_provider.dart";
import "providers/vehicle_request_provider.dart";
import "screens/home_screen.dart";
import "screens/login_screen.dart";
import "services/api_service.dart";
import "services/notification_service.dart";
import "services/push_notification_service.dart";

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await SharedPreferences.getInstance();
  await prefs.remove("vms_api_base_url");
  final apiService = ApiService();
  final notificationService = NotificationService();
  await notificationService.initialize();
  final pushNotificationService = PushNotificationService(apiService, notificationService);
  final token = prefs.getString("vms_token");
  final email = prefs.getString("vms_email");
  final role = prefs.getString("vms_role");
  final fullName = prefs.getString("vms_full_name");
  final employeeId = prefs.getString("vms_employee_id");
  final department = prefs.getString("vms_department");
  runApp(
    VmsDriverApp(
      apiService: apiService,
      notificationService: notificationService,
      pushNotificationService: pushNotificationService,
      initialEmail: email,
      initialRole: role,
      initialFullName: fullName,
      initialEmployeeId: employeeId,
      initialDepartment: department,
      isAuthenticated: token != null,
    ),
  );
}

class VmsDriverApp extends StatelessWidget {
  const VmsDriverApp({
    super.key,
    required this.apiService,
    required this.notificationService,
    required this.pushNotificationService,
    required this.initialEmail,
    required this.initialRole,
    required this.initialFullName,
    required this.initialEmployeeId,
    required this.initialDepartment,
    required this.isAuthenticated,
  });

  final ApiService apiService;
  final NotificationService notificationService;
  final PushNotificationService pushNotificationService;
  final String? initialEmail;
  final String? initialRole;
  final String? initialFullName;
  final String? initialEmployeeId;
  final String? initialDepartment;
  final bool isAuthenticated;

  static const skyBlue = Color(0xFF3FA9F5);
  static const deepBlack = Color(0xFF111111);
  static const softBlue = Color(0xFFEAF5FF);

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(
          create: (_) => AuthProvider(
            apiService,
            email: initialEmail,
            role: initialRole,
            fullName: initialFullName,
            employeeId: initialEmployeeId,
            department: initialDepartment,
            isAuthenticated: isAuthenticated,
          ),
        ),
        ChangeNotifierProvider(create: (_) => TripProvider(apiService, notificationService)),
        ChangeNotifierProvider(create: (_) => VehicleRequestProvider(apiService)),
      ],
      child: MaterialApp(
        debugShowCheckedModeBanner: false,
        title: "VMS Driver",
        theme: ThemeData(
          colorScheme: ColorScheme.fromSeed(
            seedColor: skyBlue,
            primary: skyBlue,
            surface: Colors.white,
            onSurface: deepBlack,
          ),
          scaffoldBackgroundColor: Colors.white,
          appBarTheme: const AppBarTheme(
            backgroundColor: Colors.white,
            foregroundColor: deepBlack,
            elevation: 0,
            surfaceTintColor: Colors.white,
            titleTextStyle: TextStyle(
              color: skyBlue,
              fontSize: 20,
              fontWeight: FontWeight.w800,
            ),
          ),
          navigationBarTheme: const NavigationBarThemeData(
            backgroundColor: Colors.white,
            indicatorColor: softBlue,
            iconTheme: WidgetStatePropertyAll(IconThemeData(color: deepBlack)),
            labelTextStyle: WidgetStatePropertyAll(TextStyle(color: deepBlack, fontWeight: FontWeight.w600)),
          ),
          filledButtonTheme: FilledButtonThemeData(
            style: FilledButton.styleFrom(
              backgroundColor: skyBlue,
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
            ),
          ),
          outlinedButtonTheme: OutlinedButtonThemeData(
            style: OutlinedButton.styleFrom(
              foregroundColor: skyBlue,
              side: const BorderSide(color: skyBlue),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
            ),
          ),
          chipTheme: ChipThemeData(
            backgroundColor: softBlue,
            selectedColor: softBlue,
            side: BorderSide.none,
            labelStyle: const TextStyle(color: deepBlack, fontWeight: FontWeight.w600),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(999)),
          ),
          cardTheme: const CardThemeData(
            color: Colors.white,
            surfaceTintColor: Colors.white,
          ),
          textTheme: const TextTheme(
            headlineSmall: TextStyle(color: skyBlue, fontWeight: FontWeight.w700),
            headlineMedium: TextStyle(color: skyBlue, fontWeight: FontWeight.w700),
            headlineLarge: TextStyle(color: skyBlue, fontWeight: FontWeight.w700),
            titleLarge: TextStyle(color: skyBlue, fontWeight: FontWeight.w700),
            titleMedium: TextStyle(color: deepBlack, fontWeight: FontWeight.w600),
            bodyLarge: TextStyle(color: deepBlack),
            bodyMedium: TextStyle(color: deepBlack),
            bodySmall: TextStyle(color: deepBlack),
            labelLarge: TextStyle(color: skyBlue, fontWeight: FontWeight.w600),
          ),
          useMaterial3: true,
        ),
        home: RootView(pushNotificationService: pushNotificationService),
      ),
    );
  }
}

class RootView extends StatefulWidget {
  const RootView({super.key, required this.pushNotificationService});

  final PushNotificationService pushNotificationService;

  @override
  State<RootView> createState() => _RootViewState();
}

class _RootViewState extends State<RootView> {
  bool _pushReady = false;
  StreamSubscription<PushNotificationAlert>? _pushSubscription;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final auth = context.watch<AuthProvider>();
    if (auth.isAuthenticated && !_pushReady) {
      _pushReady = true;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        widget.pushNotificationService.initialize();
        _pushSubscription ??= widget.pushNotificationService.alerts.listen(_showPushDialog);
      });
    }
    if (!auth.isAuthenticated) {
      _pushReady = false;
      _pushSubscription?.cancel();
      _pushSubscription = null;
    }
  }

  @override
  void dispose() {
    _pushSubscription?.cancel();
    super.dispose();
  }

  void _showPushDialog(PushNotificationAlert alert) {
    if (!mounted) {
      return;
    }
    final isRequestor = context.read<AuthProvider>().role == "requestor";
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(alert.title),
        content: Text(alert.body),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text("Dismiss"),
          ),
          FilledButton(
            onPressed: () {
              Navigator.of(context).pop();
              if (isRequestor) {
                context.read<VehicleRequestProvider>().refresh();
              } else {
                context.read<TripProvider>().refresh();
              }
            },
            child: Text(isRequestor ? "Refresh requests" : "Refresh tasks"),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    return LocationPermissionGate(
      child: auth.isAuthenticated ? const HomeScreen() : const LoginScreen(),
    );
  }
}

class LocationPermissionGate extends StatefulWidget {
  const LocationPermissionGate({super.key, required this.child});

  final Widget child;

  @override
  State<LocationPermissionGate> createState() => _LocationPermissionGateState();
}

class _LocationPermissionGateState extends State<LocationPermissionGate> {
  bool _checking = true;
  bool _allowed = false;
  bool _serviceDisabled = false;
  String _message = "Checking location permission...";

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _checkPermission());
  }

  Future<void> _checkPermission() async {
    setState(() {
      _checking = true;
      _serviceDisabled = false;
      _message = "Checking location permission...";
    });

    final serviceEnabled = await Geolocator.isLocationServiceEnabled();
    if (!serviceEnabled) {
      _serviceDisabled = true;
      _block("Location service is turned off. Enable location to use VMS.");
      return;
    }

    var permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) {
      permission = await Geolocator.requestPermission();
    }

    if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) {
      _block("Location permission is required. VMS cannot open without location access.");
      return;
    }

    if (mounted) {
      setState(() {
        _checking = false;
        _allowed = true;
      });
    }
  }

  void _block(String message) {
    if (!mounted) {
      return;
    }
    setState(() {
      _checking = false;
      _allowed = false;
      _message = message;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_allowed) {
      return widget.child;
    }

    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Icon(Icons.location_on_outlined, size: 56, color: VmsDriverApp.skyBlue),
              const SizedBox(height: 16),
              const Text(
                "Location access required",
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 24, fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 8),
              Text(_message, textAlign: TextAlign.center),
              const SizedBox(height: 20),
              if (_checking)
                const Center(child: CircularProgressIndicator())
              else ...[
                FilledButton(
                  onPressed: _checkPermission,
                  child: const Text("Try again"),
                ),
                const SizedBox(height: 8),
                OutlinedButton(
                  onPressed: () async {
                    if (_serviceDisabled) {
                      await Geolocator.openLocationSettings();
                    } else {
                      await Geolocator.openAppSettings();
                    }
                  },
                  child: const Text("Open settings"),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
