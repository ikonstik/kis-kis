import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../models/chat_message.dart';
import '../../models/chat_session.dart';
import '../../models/child.dart';
import '../../providers/app_providers.dart';
import '../../services/chat_service.dart';
import '../../widgets/chat_bubble.dart';

class ChildHistoryScreen extends ConsumerStatefulWidget {
  const ChildHistoryScreen({super.key, required this.childId});

  final String childId;

  @override
  ConsumerState<ChildHistoryScreen> createState() => _ChildHistoryScreenState();
}

class _ChildHistoryScreenState extends ConsumerState<ChildHistoryScreen> {
  final _scrollController = ScrollController();
  final _sessionScrollController = ScrollController();
  List<ChatSession> _sessions = [];
  ChatSession? _selectedSession;
  List<ChatMessage> _messages = [];
  bool _loadingSessions = true;
  bool _loadingMessages = false;
  String? _error;

  Child? _findChild(List<Child> children) {
    return children.where((c) => c.id == widget.childId).firstOrNull;
  }

  @override
  void initState() {
    super.initState();
    _loadSessions();
  }

  @override
  void dispose() {
    _scrollController.dispose();
    _sessionScrollController.dispose();
    super.dispose();
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.jumpTo(_scrollController.position.maxScrollExtent);
      }
    });
  }

  Future<void> _loadSessions() async {
    setState(() {
      _loadingSessions = true;
      _error = null;
    });
    try {
      final sessions =
          await ref.read(chatServiceProvider).fetchSessions(widget.childId);
      setState(() {
        _sessions = sessions;
        _selectedSession = sessions.isNotEmpty ? sessions.first : null;
        _loadingSessions = false;
      });
      if (_selectedSession != null) {
        await _loadMessages(_selectedSession!.id);
      }
    } catch (e) {
      setState(() {
        _error = e.toString();
        _loadingSessions = false;
      });
    }
  }

  Future<void> _loadMessages(String sessionId) async {
    setState(() => _loadingMessages = true);
    try {
      final page = await ref.read(chatServiceProvider).fetchMessages(
            sessionId,
            widget.childId,
          );
      setState(() {
        _messages = page.messages;
        _loadingMessages = false;
      });
      _scrollToBottom();
    } catch (e) {
      setState(() {
        _error = e.toString();
        _loadingMessages = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final childrenAsync = ref.watch(childrenProvider);
    final childName = childrenAsync.maybeWhen(
      data: (children) => _findChild(children)?.name ?? 'Ребёнок',
      orElse: () => 'Ребёнок',
    );

    return Scaffold(
      appBar: AppBar(title: Text('История · $childName')),
      body: _loadingSessions
          ? const Center(child: CircularProgressIndicator())
          : Column(
              children: [
                if (_sessions.isNotEmpty)
                  SizedBox(
                    height: 58,
                    child: Scrollbar(
                      controller: _sessionScrollController,
                      thumbVisibility: _sessions.length > 3,
                      child: ListView.separated(
                        controller: _sessionScrollController,
                        scrollDirection: Axis.horizontal,
                        primary: false,
                        padding: const EdgeInsets.fromLTRB(12, 8, 12, 10),
                        itemCount: _sessions.length,
                        separatorBuilder: (_, _) => const SizedBox(width: 8),
                        itemBuilder: (context, index) {
                          final session = _sessions[index];
                          final selected = _selectedSession?.id == session.id;
                          return ConstrainedBox(
                            constraints: const BoxConstraints(maxWidth: 220),
                            child: ChoiceChip(
                              label: Text(
                                session.title,
                                overflow: TextOverflow.ellipsis,
                              ),
                              selected: selected,
                              onSelected: (_) {
                                setState(() => _selectedSession = session);
                                _loadMessages(session.id);
                              },
                            ),
                          );
                        },
                      ),
                    ),
                  ),
                if (_error != null)
                  Padding(
                    padding: const EdgeInsets.all(12),
                    child: Text(_error!, style: const TextStyle(color: Colors.red)),
                  ),
                Expanded(
                  child: _loadingMessages
                      ? const Center(child: CircularProgressIndicator())
                      : _messages.isEmpty
                          ? const Center(child: Text('Сообщений пока нет'))
                          : ListView.separated(
                              controller: _scrollController,
                              padding: const EdgeInsets.all(16),
                              itemCount: _messages.length,
                              separatorBuilder: (_, _) =>
                                  const SizedBox(height: 12),
                              itemBuilder: (context, index) {
                                return ChatBubble(message: _messages[index]);
                              },
                            ),
                ),
              ],
            ),
    );
  }
}
