import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiService {
  // Use localhost for iOS simulator/emulator or real device IP
  // For web/macos localhost is fine.
  static const String baseUrl = 'http://127.0.0.1:8000';

  Future<String?> submitJob(String deviceId, int windowSize) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/jobs/submit'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'device_id': deviceId,
          'window_size': windowSize,
        }),
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        return data['job_id'];
      } else {
        throw Exception('Failed to submit job: ${response.body}');
      }
    } catch (e) {
      print('Error submitting job: $e');
      return null;
    }
  }

  Future<Map<String, dynamic>?> getJobStatus(String jobId) async {
    try {
      final response = await http.get(Uri.parse('$baseUrl/jobs/status/$jobId'));
      
      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      } else {
        return null;
      }
    } catch (e) {
      print('Error getting status: $e');
      return null;
    }
  }

  Future<Map<String, dynamic>?> getJobResult(String jobId) async {
    try {
      final response = await http.get(Uri.parse('$baseUrl/jobs/result/$jobId'));
      
      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      } else {
        return null;
      }
    } catch (e) {
      print('Error getting result: $e');
      return null;
    }
  }
}
