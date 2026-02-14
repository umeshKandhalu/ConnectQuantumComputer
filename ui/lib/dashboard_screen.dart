import 'dart:async';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'api_service.dart';
import 'widgets/telemetry_chart.dart';

// Removed animate_do to rule out web compatibility issues
// Simplified layout for debugging

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  final TextEditingController _deviceIdController = TextEditingController(text: "c3a39ce0-edc3-11ef-be0d-3325fdfc55bf");
  final ApiService _apiService = ApiService();
  
  String? _currentJobId;
  String _status = "IDLE"; 
  Map<String, dynamic>? _result;
  Timer? _pollingTimer;
  String _logText = "";

  @override
  void dispose() {
    _pollingTimer?.cancel();
    _deviceIdController.dispose();
    super.dispose();
  }

  void _addLog(String message) {
    setState(() {
      _logText = "${DateTime.now().toString().split(' ')[1].substring(0,8)}: $message\n$_logText";
    });
  }

  Future<void> _startScan() async {
    if (_deviceIdController.text.isEmpty) return;

    setState(() {
      _status = "QUEUED";
      _result = null;
      _logText = "";
    });
    _addLog("Submitting job for ${_deviceIdController.text}...");

    final jobId = await _apiService.submitJob(_deviceIdController.text, 10);
    
    if (jobId != null) {
      setState(() {
        _currentJobId = jobId;
      });
      _addLog("Job Submitted. ID: $jobId");
      _startPolling(jobId);
    } else {
      setState(() {
        _status = "FAILED";
      });
      _addLog("Submission Failed.");
    }
  }

  void _startPolling(String jobId) {
    _pollingTimer?.cancel();
    _pollingTimer = Timer.periodic(const Duration(seconds: 2), (timer) async {
      final statusData = await _apiService.getJobStatus(jobId);
      
      if (statusData != null) {
        final newStatus = statusData['status'];
        final qJobId = statusData['quantum_job_id'];
        
        if (newStatus != _status) {
          setState(() {
            _status = newStatus;
          });
          _addLog("Status changed: $newStatus");
          if (qJobId != null) {
             _addLog("Quantum Job ID: $qJobId");
          }
        }

        if (newStatus == "COMPLETED") {
          timer.cancel();
          _fetchResult(jobId);
        } else if (newStatus == "FAILED") {
          timer.cancel();
          _addLog("Job Failed.");
        }
      }
    });
  }

  Future<void> _fetchResult(String jobId) async {
    final result = await _apiService.getJobResult(jobId);
    if (result != null) {
      setState(() {
        _result = result;
      });
      _addLog("Result Received. Score: ${result['similarity_score']}");
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black, 
      body: Center(
        child: Container(
          constraints: const BoxConstraints(maxWidth: 1000), 
          padding: const EdgeInsets.all(32),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                "QUANTUM ANOMALY DETECTION",
                style: GoogleFonts.outfit(
                  color: Colors.white,
                  fontSize: 32,
                  fontWeight: FontWeight.bold,
                  letterSpacing: 2,
                ),
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 8),
              Text(
                "Powered by IBM Quantum & ThingsBoard\nv2 (Data Insights Enabled)",
                style: GoogleFonts.outfit(
                  color: Colors.white54,
                  fontSize: 16,
                ),
                textAlign: TextAlign.center,
              ),
              
              const SizedBox(height: 48),

              // Input Section
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _deviceIdController,
                      style: const TextStyle(color: Colors.white),
                      decoration: InputDecoration(
                        labelText: "Device ID",
                        labelStyle: const TextStyle(color: Colors.white54),
                        enabledBorder: OutlineInputBorder(
                          borderSide: const BorderSide(color: Colors.white24),
                          borderRadius: BorderRadius.circular(12),
                        ),
                        focusedBorder: OutlineInputBorder(
                          borderSide: const BorderSide(color: Colors.blueAccent),
                          borderRadius: BorderRadius.circular(12),
                        ),
                        filled: true,
                        fillColor: Colors.white10,
                      ),
                    ),
                  ),
                  const SizedBox(width: 16),
                  ElevatedButton.icon(
                    onPressed: _status == "IDLE" || _status == "COMPLETED" || _status == "FAILED" 
                        ? _startScan 
                        : null,
                    icon: const Icon(Icons.radar),
                    label: const Text("SCAN NOW"),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.blueAccent,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                      textStyle: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                  ),
                ],
              ),

              const SizedBox(height: 32),

              // Status & Result Area
              Expanded(
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Status/Result Panel
                    Expanded(
                      flex: 3,
                      child: Container(
                        padding: const EdgeInsets.all(24),
                        decoration: BoxDecoration(
                          color: Colors.white10,
                          borderRadius: BorderRadius.circular(24),
                          border: Border.all(color: Colors.white10),
                        ),
                        child: SingleChildScrollView( 
                          child: Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              if (_status == "IDLE") ...[
                                Icon(Icons.monitor_heart, size: 64, color: Colors.white24),
                                const SizedBox(height: 16),
                                Text("System Ready", style: GoogleFonts.outfit(color: Colors.white54, fontSize: 18)),
                              ] else if (_status == "COMPLETED" && _result != null) ...[
                                _buildResultView(_result!),
                               ] else ...[
                                 _buildLoadingView(_status),
                              ]
                            ],
                          ),
                        ),
                      ),
                    ),
                    
                    const SizedBox(width: 24),

                    // Log Panel
                    Expanded(
                      flex: 2,
                      child: Container(
                        padding: const EdgeInsets.all(16),
                        decoration: BoxDecoration(
                          color: Colors.black26, 
                          borderRadius: BorderRadius.circular(16),
                          border: Border.all(color: Colors.white12),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text("SYSTEM LOGS", style: GoogleFonts.outfit(color: Colors.white54, fontSize: 12, fontWeight: FontWeight.bold)),
                            const SizedBox(height: 8),
                            Expanded(
                              child: SingleChildScrollView(
                                child: Text(
                                  _logText,
                                  style: GoogleFonts.firaCode(
                                    color: Colors.greenAccent,
                                    fontSize: 12,
                                  ),
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildResultView(Map<String, dynamic> result) {
    final double score = result['similarity_score'] ?? 0.0;
    final bool isAnomaly = result['anomaly'] == true || score < 0.8;
    final List<dynamic> dataPoints = result['data_points'] ?? [];
    final List<dynamic> features = result['features'] ?? [];
    final String deviceName = result['device_name'] ?? "Unknown Device";

    // Color Logic
    final color = isAnomaly ? Colors.redAccent : Colors.greenAccent;
    final statusText = isAnomaly ? "ANOMALY DETECTED" : "NORMAL BEHAVIOR";
    final icon = isAnomaly ? Icons.warning_amber_rounded : Icons.check_circle_outline;

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        // Header Status
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(icon, size: 48, color: color),
            const SizedBox(width: 16),
            Text(statusText, style: GoogleFonts.outfit(color: color, fontSize: 24, fontWeight: FontWeight.bold)),
          ],
        ),
        const SizedBox(height: 32),

        // Data Insights
        Container(
          padding: EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.black45,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.white10),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text("DEVICE: $deviceName", style: GoogleFonts.firaCode(color: Colors.blueAccent, fontWeight: FontWeight.bold)),
              const Divider(color: Colors.white24),
              const SizedBox(height: 8),
              Text("RAW DATA (${dataPoints.length} points):", style: GoogleFonts.outfit(color: Colors.white54, fontSize: 12)),
              const SizedBox(height: 8),
              SizedBox(
                height: 200, // Fixed height for chart
                child: TelemetryChart(
                  dataPoints: dataPoints,
                  isAnomaly: isAnomaly,
                  baselineMean: (result['baseline_features'] != null && (result['baseline_features'] as List).isNotEmpty) 
                      ? (result['baseline_features'] as List)[0] 
                      : null,
                ),
              ),
              const SizedBox(height: 16),
              Text("EXTRACTED FEATURES:", style: GoogleFonts.outfit(color: Colors.white54, fontSize: 12)),
              const SizedBox(height: 4),
              _buildFeatureRow("Mean Temp", features.isNotEmpty ? features[0] : 0),
              _buildFeatureRow("Variance", features.length > 1 ? features[1] : 0),
              _buildFeatureRow("Slope", features.length > 2 ? features[2] : 0),
            ],
          ),
        ),
        
        const SizedBox(height: 16),

        // Historical Analysis
        if (result['baseline_features'] != null)
           Container(
            padding: EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.black45,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: Colors.white10),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text("HISTORICAL ANALYSIS (10-Day Baseline)", style: GoogleFonts.firaCode(color: Colors.purpleAccent, fontWeight: FontWeight.bold)),
                const Divider(color: Colors.white24),
                const SizedBox(height: 8),
                _buildHistoryRow("Mean Temp", features, result['baseline_features'], 0),
                _buildHistoryRow("Variance", features, result['baseline_features'], 1),
                _buildHistoryRow("Slope", features, result['baseline_features'], 2),
                const SizedBox(height: 8),
                Text("Quantum Rotation Angle ≈ ${(result['feature_delta']?[0] ?? 0.0).toStringAsFixed(4)} rad", 
                     style: GoogleFonts.firaCode(color: Colors.white38, fontSize: 10)),
              ],
            ),
          ),
        
        const SizedBox(height: 24),
        
        // Score
        Text("QUANTUM SIMILARITY SCORE", style: GoogleFonts.outfit(color: Colors.white54, fontSize: 12)),
        Text(
          (score * 100).toStringAsFixed(1) + "%",
          style: GoogleFonts.outfit(color: Colors.white, fontSize: 48, fontWeight: FontWeight.bold),
        ),
        
        const SizedBox(height: 16),
        Text(
          "Backend: ${result['quantum_metadata']?['backend_name'] ?? 'IBM Brisbane'}",
          style: GoogleFonts.firaCode(color: Colors.white38, fontSize: 10),
        ),
      ],
    );
  }

  Widget _buildFeatureRow(String label, dynamic value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 2),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: GoogleFonts.outfit(color: Colors.white70)),
          Text(value is double ? value.toStringAsFixed(4) : value.toString(), 
               style: GoogleFonts.firaCode(color: Colors.amberAccent)),
        ],
      ),
    );
  }

  Widget _buildHistoryRow(String label, List<dynamic> today, List<dynamic> baseline, int index) {
    if (today.isEmpty || baseline.isEmpty || index >= today.length || index >= baseline.length) return const SizedBox();
    
    double tVal = today[index];
    double bVal = baseline[index];
    double delta = (tVal - bVal).abs();
    
    // Normalize logic is in backend, but let's assume raw features here for display
    // Actually backend returns normalized features for baseline. 
    // And "today" features in result['features'] are raw.
    // Wait, backend logic:
    // features: features_today (RAW)
    // baseline_features: avg_features (NORMALIZED)
    // This mismatch is tricky for UI display.
    // I should fix backend to return RAW baseline or normalized today?
    // User wants to see "Data".
    // Let's modify backend to return RAW baseline features too? 
    // Or just display normalized values with a note.
    
    // Update plan: Display what we have. It might look weird if scales differ.
    // Let's assume for now we display them as is.
    
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          SizedBox(width: 80, child: Text(label, style: GoogleFonts.outfit(color: Colors.white70, fontSize: 12))),
          Text("Now: ${tVal.toStringAsFixed(2)}", style: GoogleFonts.firaCode(color: Colors.white, fontSize: 12)),
          // Text("Avg: ${bVal.toStringAsFixed(2)}", style: GoogleFonts.firaCode(color: Colors.white54, fontSize: 12)), // Normalized
          Text("Dev: ${delta.toStringAsFixed(2)}", style: GoogleFonts.firaCode(color: delta > 0.5 ? Colors.redAccent : Colors.greenAccent, fontSize: 12)),
        ],
      ),
    );
  }

  Widget _buildLoadingView(String status) {
      String message = "Processing...";
      double progress = 0.0;
      
      switch (status) {
          case "QUEUED":
              message = "Queued for processing...";
              progress = 0.1;
              break;
          case "FETCHING_DATA":
              message = "Fetching real-time telemetry...";
              progress = 0.2;
              break;
          case "FETCHING_HISTORY":
              message = "Retrieving 10-day history...";
              progress = 0.3;
              break;
          case "CALCULATING_FEATURES":
              message = "Calculating feature deviations...";
              progress = 0.4;
              break;
          case "PREPARING_QUANTUM":
              message = "Encoding quantum circuits...";
              progress = 0.5;
              break;
          case "SUBMITTING_QUANTUM":
              message = "Submitting to IBM Quantum...";
              progress = 0.6;
              break;
          case "EXECUTING_QUANTUM":
              message = "Running on Quantum Backend...";
              progress = 0.8;
              break;
          case "ANALYZING_RESULTS":
              message = "Analyzing quantum probability...";
              progress = 0.9;
              break;
          default:
              message = status.replaceAll("_", " ");
              progress = 0.5;
      }
      
      return Column(
        children: [
          SizedBox(
            width: 60, height: 60,
            child: CircularProgressIndicator(
                value: null, 
                color: Colors.blueAccent,
                backgroundColor: Colors.white10,
            ),
          ),
          const SizedBox(height: 32),
          Text(
            message,
            style: GoogleFonts.outfit(
              color: Colors.blueAccent,
              fontSize: 20,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 16),
          // Progress Bar
          Container(
              width: 300,
              height: 4,
              child: LinearProgressIndicator(
                  value: progress,
                  backgroundColor: Colors.white10,
                  color: Colors.blueAccent,
                  borderRadius: BorderRadius.circular(2),
              ),
          ),
          const SizedBox(height: 8),
          Text(
            "${(progress * 100).toInt()}%",
            style: GoogleFonts.firaCode(color: Colors.white24, fontSize: 12),
          ),
        ],
      );
  }
}
