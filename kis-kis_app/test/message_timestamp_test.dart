import 'package:flutter_test/flutter_test.dart';
import 'package:kis_kis_app/utils/message_timestamp.dart';

void main() {
  test('formats a timestamp from today as time only', () {
    final now = DateTime(2026, 9, 28, 18, 30);
    final createdAt = DateTime(2026, 9, 28, 7, 5);

    expect(formatMessageTimestamp(createdAt, now: now), '07:05');
  });

  test('formats yesterday with the date and time', () {
    final now = DateTime(2026, 9, 28, 18, 30);
    final createdAt = DateTime(2026, 9, 27, 23, 15);

    expect(formatMessageTimestamp(createdAt, now: now), '27.09.2026 23:15');
  });

  test('formats an older timestamp with the date and time', () {
    final now = DateTime(2026, 9, 28, 18, 30);
    final createdAt = DateTime(2024, 1, 2, 3, 4);

    expect(formatMessageTimestamp(createdAt, now: now), '02.01.2024 03:04');
  });

  test('treats a timestamp before midnight as a previous day', () {
    final now = DateTime(2026, 9, 28, 0, 1);
    final createdAt = DateTime(2026, 9, 27, 23, 59);

    expect(formatMessageTimestamp(createdAt, now: now), '27.09.2026 23:59');
  });
}
