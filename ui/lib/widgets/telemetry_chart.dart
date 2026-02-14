import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class TelemetryChart extends StatelessWidget {
  final List<dynamic> dataPoints;
  final bool isAnomaly;
  final double? baselineMean;

  const TelemetryChart({
    super.key,
    required this.dataPoints,
    required this.isAnomaly,
    this.baselineMean,
  });

  @override
  Widget build(BuildContext context) {
    if (dataPoints.isEmpty) {
      return Center(
        child: Text(
          "No Data to Display",
          style: GoogleFonts.outfit(color: Colors.white54),
        ),
      );
    }

    // Convert dynamic list to doubles
    final List<double> values = dataPoints.map((e) => (e as num).toDouble()).toList();
    
    // Calculate min/max for Y-axis scaling
    double minY = values.reduce((curr, next) => curr < next ? curr : next);
    double maxY = values.reduce((curr, next) => curr > next ? curr : next);
    
    // Add padding to Y-axis
    if (minY == maxY) {
        minY -= 1;
        maxY += 1;
    } else {
        double range = maxY - minY;
        minY -= range * 0.2;
        maxY += range * 0.2;
    }

    final lineColor = isAnomaly ? Colors.redAccent : Colors.greenAccent;
    final gradientColors = [
      lineColor.withOpacity(0.5),
      lineColor.withOpacity(0.0),
    ];

    return LineChart(
      LineChartData(
        gridData: FlGridData(
          show: true,
          drawVerticalLine: true,
          horizontalInterval: (maxY - minY) / 5,
          verticalInterval: 1,
          getDrawingHorizontalLine: (value) {
            return FlLine(
              color: Colors.white10,
              strokeWidth: 1,
            );
          },
          getDrawingVerticalLine: (value) {
            return FlLine(
              color: Colors.white10,
              strokeWidth: 1,
            );
          },
        ),
        titlesData: FlTitlesData(
          show: true,
          rightTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
          topTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
          bottomTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              reservedSize: 30,
              interval: 1,
              getTitlesWidget: (value, meta) {
                return SideTitleWidget(
                  axisSide: meta.axisSide,
                  child: Text(
                    value.toInt().toString(), 
                    style: GoogleFonts.firaCode(
                      color: Colors.white54, 
                      fontSize: 10
                    ),
                  ),
                );
              },
            ),
          ),
          leftTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              interval: (maxY - minY) / 5,
              getTitlesWidget: (value, meta) {
                return Text(
                  value.toStringAsFixed(1),
                  style: GoogleFonts.firaCode(
                    color: Colors.white54,
                    fontSize: 10,
                  ),
                );
              },
              reservedSize: 42,
            ),
          ),
        ),
        borderData: FlBorderData(
          show: true,
          border: Border.all(color: Colors.white12),
        ),
        minX: 0,
        maxX: values.length.toDouble() - 1,
        minY: minY,
        maxY: maxY,
        lineBarsData: [
          LineChartBarData(
            spots: values.asMap().entries.map((e) {
              return FlSpot(e.key.toDouble(), e.value);
            }).toList(),
            isCurved: true,
            color: lineColor,
            barWidth: 3,
            isStrokeCapRound: true,
            dotData: const FlDotData(
              show: true,
            ),
            belowBarData: BarAreaData(
              show: true,
              gradient: LinearGradient(
                colors: gradientColors,
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
              ),
            ),
          ),
        ],
        // Optional: Add baseline
        extraLinesData: baselineMean != null ? ExtraLinesData(
            horizontalLines: [
                HorizontalLine(
                    y: baselineMean!,
                    color: Colors.blueAccent.withOpacity(0.5),
                    strokeWidth: 1,
                    dashArray: [5, 5],
                    label: HorizontalLineLabel(
                        show: true,
                        alignment: Alignment.topRight,
                        padding: const EdgeInsets.only(right: 5, bottom: 5),
                        style: GoogleFonts.firaCode(color: Colors.blueAccent, fontSize: 10),
                        labelResolver: (line) => "Avg: ${baselineMean!.toStringAsFixed(1)}",
                    ),
                ),
            ],
        ) : null,
      ),
    );
  }
}
