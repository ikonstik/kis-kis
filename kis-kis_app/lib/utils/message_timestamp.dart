import 'package:intl/intl.dart';

String formatMessageTimestamp(DateTime createdAt, {DateTime? now}) {
  final localCreatedAt = createdAt.toLocal();
  final localNow = (now ?? DateTime.now()).toLocal();
  final isToday =
      localCreatedAt.year == localNow.year &&
      localCreatedAt.month == localNow.month &&
      localCreatedAt.day == localNow.day;

  return DateFormat(
    isToday ? 'HH:mm' : 'dd.MM.yyyy HH:mm',
  ).format(localCreatedAt);
}
