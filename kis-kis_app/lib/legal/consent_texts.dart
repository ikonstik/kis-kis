class ConsentDoc {
  const ConsentDoc({
    required this.type,
    required this.title,
    required this.body,
  });

  final String type;
  final String title;
  final String body;
}

String formatConsentDate(DateTime? value) {
  if (value == null) return '';
  final local = value.toLocal();
  final day = local.day.toString().padLeft(2, '0');
  final month = local.month.toString().padLeft(2, '0');
  return '$day.$month.${local.year}';
}

abstract final class ConsentTexts {
  static const version = '2026-10-17';

  static const parent = ConsentDoc(
    type: 'parent_pd',
    title: 'Согласие на обработку персональных данных',
    body:
        'Даю согласие на обработку моих персональных данных: адреса электронной '
        'почты, хеша пароля и идентификатора аккаунта. Согласие нужно, чтобы '
        'создать кабинет родителя. Его можно отозвать в разделе «Конфиденциальность»: '
        'тогда аккаунт и связанные данные будут удалены.',
  );

  static const legalRep = ConsentDoc(
    type: 'legal_rep',
    title: 'Согласие законного представителя',
    body:
        'Как законный представитель даю согласие на обработку персональных данных '
        'ребёнка для образовательной услуги: имя, класс, педагогический профиль, '
        'инструкции родителя и текст диалога.\n\n'
        'Эти данные передаются оператору сервиса GigaChat (группа Сбер) в объёме, '
        'необходимом для ответа: имя и класс ребёнка, педагогический профиль, '
        'инструкции родителя, текст диалога, включая контекст из 30 предыдущих '
        'сообщений и текущую реплику.\n\n'
        'Отказ от этого согласия прекращает услугу по ребёнку и удаляет его данные.',
  );

  static const journal = ConsentDoc(
    type: 'journal',
    title: 'Согласие на журнал срабатываний фильтра',
    body:
        'Отдельное согласие: если фильтр остановит опасный вопрос, родитель может '
        'увидеть время, категорию и фрагмент сообщения (до 120 символов). '
        'Записи хранятся 30 дней. Отказ не отключает фильтр: опасный контент '
        'по-прежнему блокируется, но в журнал не записывается. '
        'История чата при отзыве этого согласия не удаляется.',
  );

  static const all = [parent, legalRep, journal];

  static const childSafetyNotice =
      'Если вопрос опасный, я не помогу так, как ты просишь. '
      'Родитель может увидеть, что сработал фильтр';
}
