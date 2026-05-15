import "package:file_picker/file_picker.dart";
import "package:flutter/foundation.dart";
import "package:flutter/material.dart";
import "package:intl/intl.dart";
import "package:provider/provider.dart";

import "../models/attachment_file.dart";
import "../models/vehicle_request.dart";
import "../providers/auth_provider.dart";
import "../providers/vehicle_request_provider.dart";
import "../widgets/assignment_card.dart";
import "../widgets/info_tile.dart";

class RequestorHomeScreen extends StatefulWidget {
  const RequestorHomeScreen({super.key});

  @override
  State<RequestorHomeScreen> createState() => _RequestorHomeScreenState();
}

class _RequestorHomeScreenState extends State<RequestorHomeScreen> {
  static const _maxAttachmentBytes = 50 * 1024 * 1024;

  final _purposeController = TextEditingController();
  final _vehicleTypeController = TextEditingController();
  final _originController = TextEditingController();
  final _stopPointsController = TextEditingController();
  final _destinationController = TextEditingController();
  final _passengerController = TextEditingController(text: "1");
  final _remarkController = TextEditingController();
  DateTime _scheduledAt = DateTime.now().add(const Duration(hours: 1));
  DateTime? _arrivalAt;
  AttachmentFile? _attachment;
  bool _showRequestForm = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<AuthProvider>().refreshProfile();
      context.read<VehicleRequestProvider>().refresh();
    });
  }

  @override
  void dispose() {
    _purposeController.dispose();
    _vehicleTypeController.dispose();
    _originController.dispose();
    _stopPointsController.dispose();
    _destinationController.dispose();
    _passengerController.dispose();
    _remarkController.dispose();
    super.dispose();
  }

  Future<DateTime?> _pickDateTime(DateTime initialDate) async {
    final date = await showDatePicker(
      context: context,
      firstDate: DateTime.now(),
      lastDate: DateTime.now().add(const Duration(days: 365)),
      initialDate: initialDate,
    );
    if (date == null || !mounted) {
      return null;
    }
    final time = await showTimePicker(
      context: context,
      initialTime: TimeOfDay.fromDateTime(initialDate),
    );
    if (time == null) {
      return null;
    }
    return DateTime(date.year, date.month, date.day, time.hour, time.minute);
  }

  Future<void> _pickScheduledAt() async {
    final value = await _pickDateTime(_scheduledAt);
    if (value != null) {
      setState(() => _scheduledAt = value);
    }
  }

  Future<void> _pickArrivalAt() async {
    final value = await _pickDateTime(_arrivalAt ?? _scheduledAt.add(const Duration(hours: 1)));
    if (value != null) {
      setState(() => _arrivalAt = value);
    }
  }

  Future<void> _pickAttachment() async {
    final result = await FilePicker.platform.pickFiles(withData: kIsWeb);
    final file = result?.files.single;
    if (file == null) {
      return;
    }
    final attachment = AttachmentFile(
      name: file.name,
      size: file.size,
      path: kIsWeb ? null : file.path,
      bytes: kIsWeb ? file.bytes : null,
    );
    if (file.size > _maxAttachmentBytes) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Attachment must be 50 MB or smaller.")),
      );
      return;
    }
    if (!attachment.canUpload) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Unable to read selected attachment.")),
      );
      return;
    }
    setState(() => _attachment = attachment);
  }

  Future<void> _submit() async {
    final requiredValues = [
      _purposeController.text,
      _vehicleTypeController.text,
      _originController.text,
      _destinationController.text,
    ];
    if (requiredValues.any((value) => value.trim().isEmpty)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Fill all required request details before submitting.")),
      );
      return;
    }

    final passengerCount = int.tryParse(_passengerController.text) ?? 1;
    if (passengerCount < 1) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Number of passengers must be at least 1.")),
      );
      return;
    }

    final provider = context.read<VehicleRequestProvider>();
    await provider.createRequest(
      purpose: _purposeController.text.trim(),
      requestedVehicleType: _vehicleTypeController.text.trim(),
      originName: _originController.text.trim(),
      stopPoints: _stopPointsController.text
          .split("\n")
          .map((value) => value.trim())
          .where((value) => value.isNotEmpty)
          .toList(),
      destinationName: _destinationController.text.trim(),
      requestedAt: _scheduledAt,
      arrivalAt: _arrivalAt,
      passengerCount: passengerCount,
      remark: _remarkController.text.trim().isEmpty ? null : _remarkController.text.trim(),
      attachment: _attachment,
    );
    _resetForm();
  }

  void _resetForm() {
    _purposeController.clear();
    _vehicleTypeController.clear();
    _originController.clear();
    _stopPointsController.clear();
    _destinationController.clear();
    _passengerController.text = "1";
    _remarkController.clear();
    setState(() {
      _scheduledAt = DateTime.now().add(const Duration(hours: 1));
      _arrivalAt = null;
      _attachment = null;
      _showRequestForm = false;
    });
  }

  String _formatFileSize(int bytes) {
    if (bytes >= 1024 * 1024) {
      return "${(bytes / (1024 * 1024)).toStringAsFixed(1)} MB";
    }
    if (bytes >= 1024) {
      return "${(bytes / 1024).toStringAsFixed(1)} KB";
    }
    return "$bytes B";
  }

  String? _displayText(String? value) {
    final trimmed = value?.trim();
    if (trimmed == null || trimmed.isEmpty) {
      return null;
    }
    return trimmed;
  }

  void _showAssignmentDetails(VehicleRequestModel request, DateFormat formatter) {
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (context) => Padding(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 18),
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                request.purpose,
                style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 10),
              InfoTile(
                label: "Vehicle",
                value: "${request.assignedVehicleName ?? "-"} (${request.assignedVehiclePlate ?? "-"})",
                icon: Icons.directions_car_outlined,
              ),
              const SizedBox(height: 8),
              InfoTile(label: "Driver", value: request.assignedDriverName ?? "-", icon: Icons.person_outline),
              const SizedBox(height: 8),
              InfoTile(label: "Driver phone", value: request.assignedDriverPhone ?? "-", icon: Icons.phone_outlined),
              const SizedBox(height: 8),
              InfoTile(
                label: "Departure",
                value: formatter.format(DateTime.parse(request.requestedAt).toLocal()),
                icon: Icons.schedule_outlined,
              ),
              if (request.arrivalAt != null) ...[
                const SizedBox(height: 8),
                InfoTile(
                  label: "Arrival",
                  value: formatter.format(DateTime.parse(request.arrivalAt!).toLocal()),
                  icon: Icons.flag_outlined,
                ),
              ],
              const SizedBox(height: 8),
              InfoTile(
                label: "Route",
                value: "${request.originName} -> ${request.destinationName}",
                icon: Icons.route_outlined,
              ),
              if (request.stopPoints.isNotEmpty) ...[
                const SizedBox(height: 8),
                InfoTile(label: "Stops", value: request.stopPoints.join(", "), icon: Icons.location_on_outlined),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _activeAssignmentCard(VehicleRequestModel request, DateFormat formatter) {
    return InkWell(
      borderRadius: BorderRadius.circular(12),
      onTap: () => _showAssignmentDetails(request, formatter),
      child: AssignmentCard(
        title: "Assigned vehicle",
        trailing: const Icon(Icons.chevron_right_rounded),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(request.purpose, style: const TextStyle(fontWeight: FontWeight.w800)),
            const SizedBox(height: 8),
            InfoTile(
              label: "Vehicle",
              value: "${request.assignedVehicleName ?? "-"} (${request.assignedVehiclePlate ?? "-"})",
              icon: Icons.directions_car_outlined,
            ),
            const SizedBox(height: 6),
            InfoTile(
              label: "Driver",
              value: "${request.assignedDriverName ?? "-"} / ${request.assignedDriverPhone ?? "-"}",
              icon: Icons.person_outline,
            ),
            if (request.assignedTripStatus != null) ...[
              const SizedBox(height: 6),
              InfoTile(
                label: "Trip status",
                value: request.assignedTripStatus!,
                icon: Icons.route_outlined,
              ),
            ],
            const SizedBox(height: 6),
            InfoTile(
              label: "Departure",
              value: formatter.format(DateTime.parse(request.requestedAt).toLocal()),
              icon: Icons.schedule_outlined,
            ),
            const SizedBox(height: 6),
            const Text(
              "Tap for route and assignment details",
              style: TextStyle(color: Color(0xFF3FA9F5), fontWeight: FontWeight.w600),
            ),
          ],
        ),
      ),
    );
  }

  Widget _dashboardTab(VehicleRequestProvider provider, DateFormat formatter) {
    final activeAssignments = provider.requests
        .where(_isActiveAssignment)
        .toList();
    final pendingCount = provider.requests.where((request) => request.status == "pending").length;

    return RefreshIndicator(
      onRefresh: provider.refresh,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(12, 10, 12, 12),
        children: [
          const Text("Dashboard", style: TextStyle(fontSize: 24, fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          const Text("Your assigned vehicle information appears here as soon as admin arranges it.", style: TextStyle(fontSize: 13)),
          const SizedBox(height: 12),
          AssignmentCard(
            title: "Request summary",
            child: Row(
              children: [
                Expanded(child: InfoTile(label: "Active", value: "${activeAssignments.length}", icon: Icons.directions_car_outlined)),
                Expanded(child: InfoTile(label: "Pending", value: "$pendingCount", icon: Icons.pending_actions_outlined)),
              ],
            ),
          ),
          const SizedBox(height: 12),
          const Text("Active assignment", style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
          const SizedBox(height: 8),
          if (provider.isBusy && provider.requests.isEmpty)
            const Center(child: Padding(padding: EdgeInsets.all(20), child: CircularProgressIndicator()))
          else if (activeAssignments.isEmpty)
            const AssignmentCard(child: Text("No vehicle has been assigned yet."))
          else
            for (final request in activeAssignments) ...[
              _activeAssignmentCard(request, formatter),
              const SizedBox(height: 10),
            ],
        ],
      ),
    );
  }

  Widget _requestForm(VehicleRequestProvider provider, DateFormat formatter) {
    final auth = context.watch<AuthProvider>();
    final requesterName = _displayText(auth.fullName) ?? _displayText(auth.email) ?? "-";
    final employeeId = _displayText(auth.employeeId) ?? "-";
    final department = _displayText(auth.department) ?? "-";

    return RefreshIndicator(
      onRefresh: provider.refresh,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(12, 10, 12, 12),
        children: [
          Row(
            children: [
              IconButton(
                onPressed: () => setState(() => _showRequestForm = false),
                icon: const Icon(Icons.arrow_back_rounded),
                tooltip: "Back to requests",
              ),
              const SizedBox(width: 4),
              const Expanded(child: Text("New request", style: TextStyle(fontSize: 24, fontWeight: FontWeight.w800))),
            ],
          ),
          const SizedBox(height: 4),
          const Text("Submit route, departure, arrival, approval, and passenger details.", style: TextStyle(fontSize: 13)),
          const SizedBox(height: 10),
          AssignmentCard(
            child: Column(
              children: [
                Row(
                  children: [
                    Expanded(child: InfoTile(label: "Requester", value: requesterName, icon: Icons.person_outline)),
                    const SizedBox(width: 8),
                    Expanded(child: InfoTile(label: "ID", value: employeeId, icon: Icons.badge_outlined)),
                  ],
                ),
                const SizedBox(height: 8),
                InfoTile(label: "Department", value: department, icon: Icons.apartment_outlined),
                const SizedBox(height: 8),
                TextField(controller: _purposeController, decoration: const InputDecoration(labelText: "Purpose *")),
                TextField(controller: _vehicleTypeController, decoration: const InputDecoration(labelText: "Requested Vehicle Type *")),
                TextField(controller: _originController, decoration: const InputDecoration(labelText: "Starting Point *")),
                TextField(
                  controller: _stopPointsController,
                  minLines: 2,
                  maxLines: 4,
                  decoration: const InputDecoration(labelText: "Stop Points", hintText: "Enter one stop per line"),
                ),
                TextField(controller: _destinationController, decoration: const InputDecoration(labelText: "Ending Point *")),
                TextField(
                  controller: _passengerController,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(labelText: "Number of Passengers *"),
                ),
                const SizedBox(height: 8),
                _DateRow(label: "Departure", value: formatter.format(_scheduledAt), onPressed: _pickScheduledAt),
                _DateRow(
                  label: "Arrival",
                  value: _arrivalAt == null ? "Select arrival date and time" : formatter.format(_arrivalAt!),
                  onPressed: _pickArrivalAt,
                ),
                TextField(
                  controller: _remarkController,
                  minLines: 2,
                  maxLines: 3,
                  decoration: const InputDecoration(labelText: "Remark"),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        _attachment == null ? "No attachment selected" : "${_attachment!.name} (${_formatFileSize(_attachment!.size)})",
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                    TextButton(onPressed: _pickAttachment, child: const Text("Attach")),
                    if (_attachment != null)
                      IconButton(
                        onPressed: () => setState(() => _attachment = null),
                        icon: const Icon(Icons.close_rounded),
                        tooltip: "Remove attachment",
                      ),
                  ],
                ),
                const SizedBox(height: 10),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton(
                    onPressed: provider.isBusy ? null : _submit,
                    child: Text(provider.isBusy ? "Submitting..." : "Submit request"),
                  ),
                ),
                if (provider.message != null) ...[
                  const SizedBox(height: 6),
                  Text(provider.message!, style: const TextStyle(color: Color(0xFF3FA9F5))),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _requestTab(VehicleRequestProvider provider, DateFormat formatter) {
    if (_showRequestForm) {
      return _requestForm(provider, formatter);
    }

    final openRequests = provider.requests.where((request) => request.status == "pending").toList();

    return RefreshIndicator(
      onRefresh: provider.refresh,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(12, 10, 12, 12),
        children: [
          Row(
            children: [
              const Expanded(child: Text("Requests", style: TextStyle(fontSize: 24, fontWeight: FontWeight.w800))),
              FilledButton.icon(
                onPressed: () => setState(() => _showRequestForm = true),
                icon: const Icon(Icons.add_rounded),
                label: const Text("New"),
              ),
            ],
          ),
          const SizedBox(height: 4),
          const Text("Pending request forms stay here until admin arranges or rejects them.", style: TextStyle(fontSize: 13)),
          const SizedBox(height: 10),
          if (provider.isBusy && provider.requests.isEmpty)
            const Center(child: Padding(padding: EdgeInsets.all(20), child: CircularProgressIndicator()))
          else if (openRequests.isEmpty)
            AssignmentCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text("No pending requests."),
                  const SizedBox(height: 10),
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton.icon(
                      onPressed: () => setState(() => _showRequestForm = true),
                      icon: const Icon(Icons.add_rounded),
                      label: const Text("Create request"),
                    ),
                  ),
                ],
              ),
            )
          else
            for (final request in openRequests) ...[
              _requestListCard(request, formatter),
              const SizedBox(height: 10),
            ],
        ],
      ),
    );
  }

  Widget _historyTab(VehicleRequestProvider provider, DateFormat formatter) {
    final completedRequests = provider.requests
        .where((request) => _isCompletedAssignment(request) || request.status == "rejected")
        .toList();

    return RefreshIndicator(
      onRefresh: provider.refresh,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(12, 10, 12, 12),
        children: [
          const Text("History", style: TextStyle(fontSize: 24, fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          const Text("Completed trips and closed request forms only.", style: TextStyle(fontSize: 13)),
          const SizedBox(height: 10),
          if (provider.isBusy && provider.requests.isEmpty)
            const Center(child: Padding(padding: EdgeInsets.all(20), child: CircularProgressIndicator()))
          else if (completedRequests.isEmpty)
            const AssignmentCard(child: Text("No completed request history yet."))
          else
            for (final request in completedRequests) ...[
              _requestHistoryCard(request, formatter),
              const SizedBox(height: 10),
            ],
        ],
      ),
    );
  }

  bool _isActiveAssignment(VehicleRequestModel request) {
    return request.status == "assigned" &&
        (request.assignedTaskStatus == "assigned" || request.assignedTaskStatus == "in_progress");
  }

  bool _isCompletedAssignment(VehicleRequestModel request) {
    return request.assignedTaskStatus == "completed" || request.assignedTripStatus == "completed";
  }

  Widget _requestListCard(VehicleRequestModel request, DateFormat formatter) {
    return AssignmentCard(
      title: request.purpose,
      trailing: Chip(label: Text(request.status)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          InfoTile(label: "Route", value: "${request.originName} -> ${request.destinationName}", icon: Icons.route_outlined),
          if (request.stopPoints.isNotEmpty) ...[
            const SizedBox(height: 6),
            InfoTile(label: "Stops", value: request.stopPoints.join(", "), icon: Icons.location_on_outlined),
          ],
          const SizedBox(height: 6),
          InfoTile(label: "Departure", value: formatter.format(DateTime.parse(request.requestedAt).toLocal()), icon: Icons.schedule_outlined),
          if (request.arrivalAt != null) ...[
            const SizedBox(height: 6),
            InfoTile(label: "Arrival", value: formatter.format(DateTime.parse(request.arrivalAt!).toLocal()), icon: Icons.flag_outlined),
          ],
          const SizedBox(height: 6),
          InfoTile(label: "Passengers", value: "${request.passengerCount}", icon: Icons.groups_outlined),
          if (request.requestedVehicleType != null) ...[
            const SizedBox(height: 6),
            InfoTile(label: "Vehicle type", value: request.requestedVehicleType!, icon: Icons.directions_car_outlined),
          ],
        ],
      ),
    );
  }

  Widget _requestHistoryCard(VehicleRequestModel request, DateFormat formatter) {
    return AssignmentCard(
      title: request.purpose,
      trailing: Chip(label: Text(request.status)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          InfoTile(label: "Requester", value: request.requesterName ?? "-"),
          const SizedBox(height: 6),
          InfoTile(label: "Route", value: "${request.originName} -> ${request.destinationName}"),
          if (request.stopPoints.isNotEmpty) ...[
            const SizedBox(height: 6),
            InfoTile(label: "Stops", value: request.stopPoints.join(", ")),
          ],
          const SizedBox(height: 6),
          InfoTile(label: "Departure", value: formatter.format(DateTime.parse(request.requestedAt).toLocal())),
          if (request.arrivalAt != null) ...[
            const SizedBox(height: 6),
            InfoTile(label: "Arrival", value: formatter.format(DateTime.parse(request.arrivalAt!).toLocal())),
          ],
          const SizedBox(height: 6),
          InfoTile(label: "Passengers", value: "${request.passengerCount}"),
          if (request.requestedVehicleType != null) ...[
            const SizedBox(height: 6),
            InfoTile(label: "Vehicle type", value: request.requestedVehicleType!),
          ],
          if (request.attachmentName != null) ...[
            const SizedBox(height: 6),
            InfoTile(label: "Attachment", value: request.attachmentName!),
          ],
          if (request.status == "assigned") ...[
            const SizedBox(height: 6),
            InfoTile(label: "Vehicle", value: "${request.assignedVehicleName ?? "-"} (${request.assignedVehiclePlate ?? "-"})"),
            const SizedBox(height: 6),
            InfoTile(label: "Driver", value: "${request.assignedDriverName ?? "-"} / ${request.assignedDriverPhone ?? "-"}"),
            if (request.assignedTripStatus != null) ...[
              const SizedBox(height: 6),
              InfoTile(label: "Trip status", value: request.assignedTripStatus!),
            ],
          ],
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<VehicleRequestProvider>();
    final formatter = DateFormat("dd-MMM-yyyy hh:mm a");

    return DefaultTabController(
      length: 3,
      child: Column(
        children: [
          Expanded(
            child: TabBarView(
              children: [
                _dashboardTab(provider, formatter),
                _requestTab(provider, formatter),
                _historyTab(provider, formatter),
              ],
            ),
          ),
          const Material(
            color: Colors.white,
            child: SafeArea(
              top: false,
              child: TabBar(
                tabs: [
                  Tab(icon: Icon(Icons.space_dashboard_outlined), text: "Dashboard"),
                  Tab(icon: Icon(Icons.edit_note_outlined), text: "Request"),
                  Tab(icon: Icon(Icons.history_outlined), text: "History"),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _DateRow extends StatelessWidget {
  const _DateRow({required this.label, required this.value, required this.onPressed});

  final String label;
  final String value;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(child: Text("$label: $value")),
        TextButton(onPressed: onPressed, child: const Text("Change")),
      ],
    );
  }
}
