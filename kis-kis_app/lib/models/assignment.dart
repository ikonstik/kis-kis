class AssignmentDraft {
  const AssignmentDraft({required this.prompt, required this.answer});

  factory AssignmentDraft.fromJson(Map<String, dynamic> json) {
    return AssignmentDraft(
      prompt: json['prompt'] as String,
      answer: json['answer'] as String,
    );
  }

  final String prompt;
  final String answer;

  Map<String, dynamic> toJson() => {'prompt': prompt, 'answer': answer};
}

class AssignmentDraftBatch {
  const AssignmentDraftBatch({required this.title, required this.candidates});

  factory AssignmentDraftBatch.fromJson(Map<String, dynamic> json) {
    final list = json['candidates'] as List<dynamic>? ?? [];
    return AssignmentDraftBatch(
      title: json['title'] as String? ?? 'Задания',
      candidates: list
          .map((item) => AssignmentDraft.fromJson(item as Map<String, dynamic>))
          .toList(),
    );
  }

  final String title;
  final List<AssignmentDraft> candidates;
}

class AssignmentTask {
  const AssignmentTask({
    required this.id,
    required this.position,
    required this.prompt,
    required this.status,
    this.childAnswer,
    this.feedback,
    this.stars = 1,
    this.attempts = 0,
    this.answeredAt,
  });

  factory AssignmentTask.fromJson(Map<String, dynamic> json) {
    return AssignmentTask(
      id: json['id'] as String,
      position: json['position'] as int,
      prompt: json['prompt'] as String,
      status: json['status'] as String? ?? 'pending',
      childAnswer: json['child_answer'] as String?,
      feedback: json['feedback'] as String?,
      stars: json['stars'] as int? ?? 1,
      attempts: json['attempts'] as int? ?? 0,
      answeredAt: json['answered_at'] != null
          ? DateTime.parse(json['answered_at'] as String)
          : null,
    );
  }

  final String id;
  final int position;
  final String prompt;
  final String status;
  final String? childAnswer;
  final String? feedback;
  final int stars;
  final int attempts;
  final DateTime? answeredAt;

  bool get isCorrect => status == 'correct';
  bool get isSkipped => status == 'skipped';
}

class Assignment {
  const Assignment({
    required this.id,
    required this.childId,
    this.sourceSessionId,
    this.parentInstructions,
    required this.chatSessionId,
    required this.title,
    required this.status,
    this.starsAwarded = 0,
    this.starsPossible = 0,
    this.tasksTotal = 0,
    this.tasksCorrect = 0,
    required this.createdAt,
    this.completedAt,
    this.tasks = const [],
  });

  factory Assignment.fromJson(Map<String, dynamic> json) {
    final tasks = json['tasks'] as List<dynamic>? ?? [];
    return Assignment(
      id: json['id'] as String,
      childId: json['child_id'] as String,
      sourceSessionId: json['source_session_id'] as String?,
      parentInstructions: json['parent_instructions'] as String?,
      chatSessionId: json['chat_session_id'] as String,
      title: json['title'] as String,
      status: json['status'] as String? ?? 'open',
      starsAwarded: json['stars_awarded'] as int? ?? 0,
      starsPossible: json['stars_possible'] as int? ?? 0,
      tasksTotal: json['tasks_total'] as int? ?? 0,
      tasksCorrect: json['tasks_correct'] as int? ?? 0,
      createdAt: DateTime.parse(json['created_at'] as String),
      completedAt: json['completed_at'] != null
          ? DateTime.parse(json['completed_at'] as String)
          : null,
      tasks: tasks
          .map((e) => AssignmentTask.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }

  final String id;
  final String childId;
  final String? sourceSessionId;
  final String? parentInstructions;
  final String chatSessionId;
  final String title;
  final String status;
  final int starsAwarded;
  final int starsPossible;
  final int tasksTotal;
  final int tasksCorrect;
  final DateTime createdAt;
  final DateTime? completedAt;
  final List<AssignmentTask> tasks;

  bool get isCompleted => status == 'completed';

  String get progressLabel => '$tasksCorrect / $tasksTotal';
}

class AssignmentProgress {
  const AssignmentProgress({
    this.attempts = 0,
    this.canSkip = false,
    this.taskPosition,
    this.tasksTotal = 0,
    this.status = 'open',
  });

  factory AssignmentProgress.fromJson(Map<String, dynamic> json) {
    final currentTask = json['current_task'] as Map<String, dynamic>?;
    return AssignmentProgress(
      attempts:
          json['attempts'] as int? ?? currentTask?['attempts'] as int? ?? 0,
      canSkip:
          json['can_skip'] as bool? ??
          currentTask?['can_skip'] as bool? ??
          false,
      taskPosition: json['task_position'] as int?,
      tasksTotal: json['tasks_total'] as int? ?? 0,
      status: json['status'] as String? ?? 'open',
    );
  }

  final int attempts;
  final bool canSkip;
  final int? taskPosition;
  final int tasksTotal;
  final String status;

  bool get isCompleted => status == 'completed';
}

class AssignmentSkipResult {
  const AssignmentSkipResult({required this.reply, required this.progress});

  factory AssignmentSkipResult.fromJson(Map<String, dynamic> json) {
    return AssignmentSkipResult(
      reply: json['reply'] as String? ?? '',
      progress: AssignmentProgress.fromJson(
        json['progress'] as Map<String, dynamic>? ?? const {},
      ),
    );
  }

  final String reply;
  final AssignmentProgress progress;
}

class AssignmentList {
  const AssignmentList({
    required this.assignments,
    required this.total,
    this.starsEarned = 0,
  });

  factory AssignmentList.fromJson(Map<String, dynamic> json) {
    final list = json['assignments'] as List<dynamic>? ?? [];
    return AssignmentList(
      assignments: list
          .map((e) => Assignment.fromJson(e as Map<String, dynamic>))
          .toList(),
      total: json['total'] as int? ?? 0,
      starsEarned: json['stars_earned'] as int? ?? 0,
    );
  }

  final List<Assignment> assignments;
  final int total;
  final int starsEarned;
}
