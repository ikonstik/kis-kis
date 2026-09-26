import 'package:flutter/material.dart';
import 'package:flutter_markdown/flutter_markdown.dart';
import 'package:flutter_math_fork/flutter_math.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kis_kis_app/widgets/assistant_message_content.dart';

void main() {
  Widget buildSubject(String content) {
    return MaterialApp(
      home: Scaffold(body: AssistantMessageContent(content: content)),
    );
  }

  testWidgets('renders Markdown together with inline LaTeX', (tester) async {
    await tester.pumpWidget(
      buildSubject(r'**Формула скорости:** $v = \frac{S}{t}$ и обычный текст.'),
    );

    expect(find.byType(MarkdownBody), findsOneWidget);
    expect(find.byType(Math), findsOneWidget);
    final math = tester.widget<Math>(find.byType(Math));
    expect(math.parseError, isNull);
    expect(math.mathStyle, MathStyle.text);
  });

  testWidgets('renders display LaTeX without breaking Markdown', (
    tester,
  ) async {
    await tester.pumpWidget(
      buildSubject(
        '### Решение\n\n'
        r'$$\frac{a + b}{c}$$'
        '\n\n- первый пункт\n- второй пункт',
      ),
    );

    expect(find.byType(Math), findsOneWidget);
    final math = tester.widget<Math>(find.byType(Math));
    expect(math.parseError, isNull);
    expect(math.mathStyle, MathStyle.display);
    expect(find.text('Решение'), findsOneWidget);
    expect(find.text('первый пункт'), findsOneWidget);
    expect(find.text('второй пункт'), findsOneWidget);
  });

  testWidgets('shows streaming placeholder for empty content', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: AssistantMessageContent(content: '', isStreaming: true),
        ),
      ),
    );

    expect(find.text('...'), findsOneWidget);
    expect(find.byType(MarkdownBody), findsNothing);
  });

  testWidgets('keeps escaped dollars as ordinary Markdown', (tester) async {
    await tester.pumpWidget(buildSubject(r'Цена \$5 и **важный текст**.'));

    expect(find.byType(Math), findsNothing);
    expect(find.textContaining(r'$5', findRichText: true), findsOneWidget);
    expect(
      find.textContaining('важный текст', findRichText: true),
      findsOneWidget,
    );
  });
}
