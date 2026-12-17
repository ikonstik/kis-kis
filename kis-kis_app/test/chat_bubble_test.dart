import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kis_kis_app/models/chat_message.dart';
import 'package:kis_kis_app/widgets/chat_bubble.dart';

void main() {
  testWidgets('streaming status takes priority over the timestamp', (
    tester,
  ) async {
    final message = ChatMessage(
      id: 'message-id',
      chatSessionId: 'session-id',
      content: 'Ответ',
      role: MessageRole.assistant,
      createdAt: DateTime(2024, 1, 2, 3, 4),
      isStreaming: true,
    );

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(body: ChatBubble(message: message)),
      ),
    );

    expect(find.text('печатает...'), findsOneWidget);
    expect(find.text('02.01.2024 03:04'), findsNothing);
  });

  testWidgets('plain child text stays text and a formula is not shown raw', (
    tester,
  ) async {
    final textMessage = ChatMessage(
      id: 'text',
      chatSessionId: 'session-id',
      content: 'Помоги с задачей',
      role: MessageRole.user,
      createdAt: DateTime(2024, 1, 2, 3, 4),
    );
    final formulaMessage = ChatMessage(
      id: 'formula',
      chatSessionId: 'session-id',
      content: r'$3x+5$',
      role: MessageRole.user,
      createdAt: DateTime(2024, 1, 2, 3, 5),
    );

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Column(
            children: [
              ChatBubble(message: textMessage),
              ChatBubble(message: formulaMessage),
            ],
          ),
        ),
      ),
    );
    await tester.pump();

    expect(find.text('Помоги с задачей'), findsOneWidget);
    expect(find.text(r'$3x+5$'), findsNothing);
  });
}
