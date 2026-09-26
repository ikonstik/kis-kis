import 'package:flutter/material.dart';
import 'package:flutter_markdown/flutter_markdown.dart';
import 'package:flutter_math_fork/flutter_math.dart';
import 'package:markdown/markdown.dart' as md;

/// Renders assistant text as Markdown, with inline `$...$` and display
/// `$$...$$` LaTeX expressions.
class AssistantMessageContent extends StatelessWidget {
  const AssistantMessageContent({
    super.key,
    required this.content,
    this.isStreaming = false,
  });

  final String content;
  final bool isStreaming;

  @override
  Widget build(BuildContext context) {
    if (content.isEmpty && isStreaming) {
      return const SizedBox(
        width: 24,
        height: 18,
        child: Align(
          alignment: Alignment.centerLeft,
          child: Text('...', style: TextStyle(color: Color(0xFF2D2A4A))),
        ),
      );
    }

    return MarkdownBody(
      data: content,
      shrinkWrap: true,
      selectable: true,
      inlineSyntaxes: [_DisplayMathSyntax(), _InlineMathSyntax()],
      builders: {
        'math-inline': _MathBuilder(displayMode: false),
        'math-display': _MathBuilder(displayMode: true),
      },
      styleSheet: MarkdownStyleSheet(
        p: const TextStyle(color: Color(0xFF2D2A4A), fontSize: 15, height: 1.4),
        h1: const TextStyle(
          color: Color(0xFF2D2A4A),
          fontSize: 20,
          fontWeight: FontWeight.bold,
        ),
        h2: const TextStyle(
          color: Color(0xFF2D2A4A),
          fontSize: 18,
          fontWeight: FontWeight.bold,
        ),
        h3: const TextStyle(
          color: Color(0xFF2D2A4A),
          fontSize: 16,
          fontWeight: FontWeight.w600,
        ),
        listBullet: const TextStyle(color: Color(0xFF2D2A4A), fontSize: 15),
        code: TextStyle(
          color: const Color(0xFF2D2A4A),
          fontSize: 14,
          backgroundColor: Colors.grey.shade200,
          fontFamily: 'monospace',
        ),
        codeblockDecoration: BoxDecoration(
          color: Colors.grey.shade100,
          borderRadius: BorderRadius.circular(8),
        ),
        blockquote: const TextStyle(
          color: Color(0xFF5C5878),
          fontSize: 15,
          fontStyle: FontStyle.italic,
        ),
        blockquoteDecoration: BoxDecoration(
          border: Border(
            left: BorderSide(color: Colors.grey.shade400, width: 3),
          ),
        ),
        a: TextStyle(
          color: Theme.of(context).colorScheme.primary,
          decoration: TextDecoration.underline,
        ),
      ),
    );
  }
}

class _InlineMathSyntax extends md.InlineSyntax {
  _InlineMathSyntax()
    : super(r'(?<!\\)\$(?!\$)(.+?)(?<!\\)\$', startCharacter: 36);

  @override
  bool onMatch(md.InlineParser parser, Match match) {
    parser.addNode(md.Element.text('math-inline', match.group(1)!));
    return true;
  }
}

class _DisplayMathSyntax extends md.InlineSyntax {
  _DisplayMathSyntax()
    : super(r'(?<!\\)\$\$([\s\S]+?)(?<!\\)\$\$', startCharacter: 36);

  @override
  bool onMatch(md.InlineParser parser, Match match) {
    parser.addNode(md.Element.text('math-display', match.group(1)!.trim()));
    return true;
  }
}

class _MathBuilder extends MarkdownElementBuilder {
  _MathBuilder({required this.displayMode});

  final bool displayMode;

  @override
  Widget? visitElementAfterWithContext(
    BuildContext context,
    md.Element element,
    TextStyle? preferredStyle,
    TextStyle? parentStyle,
  ) {
    final expression = element.textContent;
    final math = Math.tex(
      expression,
      mathStyle: displayMode ? MathStyle.display : MathStyle.text,
      textStyle: (parentStyle ?? preferredStyle)?.copyWith(
        color: const Color(0xFF2D2A4A),
      ),
      onErrorFallback: (error) => Text(
        displayMode ? '\$\$$expression\$\$' : '\$$expression\$',
        style: parentStyle ?? preferredStyle,
      ),
    );

    if (!displayMode) return math;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: math,
      ),
    );
  }
}
