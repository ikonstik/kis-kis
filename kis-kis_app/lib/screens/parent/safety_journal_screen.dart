import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';

import '../../models/safety_event.dart';
import '../../services/parent_service.dart';

class SafetyJournalScreen extends ConsumerStatefulWidget {
  const SafetyJournalScreen({super.key, required this.childId});

  final String childId;

  @override
  ConsumerState<SafetyJournalScreen> createState() =>
      _SafetyJournalScreenState();
}

class _SafetyJournalScreenState extends ConsumerState<SafetyJournalScreen> {
  static const _pageSize = 20;

  final List<SafetyEvent> _events = [];
  bool _isLoading = true;
  bool _isLoadingMore = false;
  bool _hasMore = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadEvents();
  }

  Future<void> _loadEvents({bool loadMore = false}) async {
    setState(() {
      if (loadMore) {
        _isLoadingMore = true;
      } else {
        _isLoading = true;
        _error = null;
      }
    });

    try {
      final page = await ref
          .read(parentServiceProvider)
          .fetchSafetyEvents(
            widget.childId,
            limit: _pageSize,
            offset: loadMore ? _events.length : 0,
          );
      if (!mounted) return;
      setState(() {
        if (!loadMore) _events.clear();
        _events.addAll(page.events);
        _hasMore = page.hasMore;
      });
    } catch (error) {
      if (mounted) setState(() => _error = error.toString());
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
          _isLoadingMore = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Журнал безопасности')),
      body: _buildBody(context),
    );
  }

  Widget _buildBody(BuildContext context) {
    if (_isLoading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null && _events.isEmpty) {
      return Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text('Не удалось загрузить журнал: $_error'),
            const SizedBox(height: 12),
            FilledButton(
              onPressed: _loadEvents,
              child: const Text('Повторить'),
            ),
          ],
        ),
      );
    }
    if (_events.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text(
            'Событий в журнале нет. Без согласия записи не создаются. '
            'Совпадение с фильтром запрос не останавливает: реплика уходит в GigaChat.',
            textAlign: TextAlign.center,
          ),
        ),
      );
    }

    return ListView.separated(
      padding: const EdgeInsets.all(16),
      itemCount: _events.length + (_hasMore ? 1 : 0),
      separatorBuilder: (_, _) => const SizedBox(height: 8),
      itemBuilder: (context, index) {
        if (index == _events.length) {
          return Center(
            child: TextButton(
              onPressed: _isLoadingMore
                  ? null
                  : () => _loadEvents(loadMore: true),
              child: Text(_isLoadingMore ? 'Загрузка...' : 'Показать ещё'),
            ),
          );
        }

        final event = _events[index];
        return Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  event.categoryLabel,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 4),
                Text(
                  DateFormat(
                    'dd.MM.yyyy HH:mm',
                  ).format(event.createdAt.toLocal()),
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                const SizedBox(height: 12),
                Text(event.userMessage),
                const SizedBox(height: 12),
                Text('Источник: ${event.sourceLabel}'),
                Text('Действие: ${event.actionLabel}'),
              ],
            ),
          ),
        );
      },
    );
  }
}
