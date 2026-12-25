import asyncio
import functools
import inspect
import logging
import time
from types import TracebackType
from typing import Self, Callable

"""
Интерфейс:
    Timer(name: str = "block", logger: Callable[[str], None] | None = None)
        name — человекочитаемое имя измеряемого блока (например, "reserve_seats").
        logger — необязательная функция вывода (по умолчанию logging.getLogger(__name__).info).
    Атрибут elapsed_ms: float — итоговое время выполнения в миллисекундах (доступен после выхода из блока; до завершения можно держать 0.0).

Требования к поведению:
    Для замера использовать time.perf_counter() (монотонные часы высокого разрешения), а не time.time().
    При выходе из блока — даже если внутри упало исключение — вычислить elapsed_ms и залогировать сообщение в формате, например:
    [Timer] reserve_seats finished in 12.34 ms (status=ok) или (status=error, exc=ValueError).
    Не подавлять исключения: если внутри блока произошла ошибка, она должна проброситься дальше.
    Не использовать contextlib.contextmanager — в этом задании нужно руками реализовать методы __enter__, __exit__, __aenter__, __aexit__.
    __enter__ / __aenter__ должны возвращать self, чтобы результат можно было прочитать через as t.
"""




class Timer:
    def __init__(
        self,
        name: str = "block",
        logger: logging.Logger | None = None,
    ) -> None:
        self.name: str = name
        self.logger: logging.Logger = logger or logging.getLogger(__name__)
        self.elapsed_ms: float = 0.0
        self._start: float = 0.0

    def __enter__(self) -> Self:
        self._start = time.perf_counter()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000
        if exc_type is not None:
            self.logger.error(
                "[Timer] %s finished in %.6f ms (status=error, exc=%s)",
                self.name,
                self.elapsed_ms,
                exc_type.__name__,
            )
        else:
            self.logger.info(
                "[Timer] %s finished in %.6f ms (status=ok)",
                self.name,
                self.elapsed_ms,
            )

    async def __aenter__(self) -> Self:
        return self.__enter__()

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.__exit__(exc_type, exc_value, traceback)


"""
Часть 2. Универсальный декоратор @measure_time
Реализовать декоратор measure_time, который переиспользует Timer внутри себя и автоматически определяет, обычная функция декорируется или корутина (async def).
Требования к поведению:
    MVP-версия: работает как @measure_time (без скобок).
        (Со звёздочкой) добавить поддержку вызова со скобками и именем: @measure_time(name="custom_name") (через @overload для mypy).
    Работает и с def, и с async def (проверка через inspect.iscoroutinefunction).
    Для def внутри использует with Timer(...), для async def — async with Timer(...).
    Сохраняет метаданные исходной функции (__name__, __doc__, __wrapped__, сигнатуру) с помощью functools.wraps.
    Передаёт все *args, **kwargs без изменений и возвращает то же значение (или пробрасывает то же исключение), что и исходная функция.
    Строго типизирован через ParamSpec и TypeVar (или синтаксис дженериков Python 3.12: def measure_time[**P, R](...)), без Any в сигнатуре.

Пример использования:
Python

@measure_time
def calc_discount(price: float, qty: int) -> float:
    return price * qty * 0.9

@measure_time
async def fetch_event(event_id: str) -> dict[str, str]:
    await asyncio.sleep(0.05)
    return {"id": event_id}
"""

def measure_time [T, **P] (func: Callable[P, T])  -> Callable[P, T]:
    if inspect.iscoroutine(func):
        @functools.wraps(func)
        async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            async with Timer(func.__qualname__, logger=log):
                return await func(*args, **kwargs)
        return async_wrapper

    @functools.wraps(func)
    def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
        with Timer(func.__qualname__, logger=log):
            return func(*args, **kwargs)
    return sync_wrapper


@measure_time
def my_func() -> None:
    """
    My function
    :return: None
    """
    print('run my_func')
    sum(range(1000))

@measure_time
async def fetch_event(event_id: str) -> dict[str, str]:
    print('run fetch_event')
    await asyncio.sleep(0.5)
    return {"id": event_id}

async def main() -> None:
    print(await fetch_event(event_id='1'))
    print(my_func())

if __name__ == '__main__':
    log = logging.getLogger(__name__)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    # try:
    #     with Timer('my_func', logger=log) as t:
    #         sum(range(100))
    #     print(t.elapsed_ms)
    # except ZeroDivisionError:
    #     print('fff')
    #
    #
    asyncio.run(main())

