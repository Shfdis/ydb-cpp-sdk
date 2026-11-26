from pathlib import Path

clock = """#include <chrono>
#include <cstdio>

static long long OidcTraceUs() {
    return std::chrono::duration_cast<std::chrono::microseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}
"""


def edit(path, start, changes):
    source = Path(path)
    data = source.read_text()
    if data.count(start) != 1:
        raise RuntimeError(f"Unexpected header anchor in {path}")
    data = data.replace(start, start + "\n" + clock, 1)
    for old, new in changes:
        if data.count(old) != 1:
            raise RuntimeError(f"Unexpected source anchor in {path}: {old}")
        data = data.replace(old, new, 1)
    source.write_text(data)


edit(
    "util/network/socket.cpp",
    '#include <util/system/byteorder.h>\n',
    [
        (
            "    const ssize_t ret = S_.Recv(buf, len);",
            """    const auto started = OidcTraceUs();
    const ssize_t ret = S_.Recv(buf, len);
    std::fprintf(stderr, "OIDC recv end=%lld elapsed_us=%lld fd=%lld asked=%zu got=%lld\\n",
        OidcTraceUs(), OidcTraceUs() - started, static_cast<long long>(S_.Fd()), len, static_cast<long long>(ret));""",
        ),
        (
            '    CheckedSetSockOpt(s, SOL_SOCKET, SO_RCVTIMEO, timeout, "recv timeout");',
            """    std::fprintf(stderr, "OIDC setsockopt at=%lld fd=%lld sec=%ld msec=%ld\\n",
        OidcTraceUs(), static_cast<long long>(s), sec, msec);
    CheckedSetSockOpt(s, SOL_SOCKET, SO_RCVTIMEO, timeout, "recv timeout");""",
        ),
    ],
)
edit(
    "tests/unit/client/oidc/helpers/test_server.cpp",
    '#include "test_server.h"\n',
    [
        (
            """        for (const char c : reply.Body) {
            params.Output.Write(c);
            params.Output.Flush();
            Sleep(replyDelay);
        }""",
            """        std::fprintf(stderr, "OIDC server body at=%lld size=%zu\\n", OidcTraceUs(), reply.Body.size());
        size_t sent = 0;
        for (const char c : reply.Body) {
            const auto started = OidcTraceUs();
            params.Output.Write(c);
            params.Output.Flush();
            const auto flushed = OidcTraceUs();
            Sleep(replyDelay);
            std::fprintf(stderr, "OIDC server byte=%zu at=%lld flush_us=%lld sleep_us=%lld\\n",
                ++sent, started, flushed - started, OidcTraceUs() - flushed);
        }
        std::fprintf(stderr, "OIDC server done at=%lld\\n", OidcTraceUs());""",
        ),
    ],
)
edit(
    "src/client/types/credentials/oidc/protocol.cpp",
    "#include <algorithm>\n",
    [
        (
            "        status = client.DoRequestRaw(request, &response, nullptr, requestCancellation.Token());",
            """        std::fprintf(stderr, "OIDC request start at=%lld timed=%d budget_us=%llu\\n",
            OidcTraceUs(), deadline != TInstant::Max(), static_cast<unsigned long long>(remaining.MicroSeconds()));
        status = client.DoRequestRaw(request, &response, nullptr, requestCancellation.Token());
        std::fprintf(stderr, "OIDC request done at=%lld status=%u bytes=%zu\\n", OidcTraceUs(), status, response.Body.size());""",
        ),
        (
            "    } catch (const std::exception&) {\n        Cancellation.ThrowIfCancellationRequested();",
            """    } catch (const std::exception& e) {
        std::fprintf(stderr, "OIDC transport error at=%lld: %s\\n", OidcTraceUs(), e.what());
        Cancellation.ThrowIfCancellationRequested();""",
        ),
    ],
)
edit(
    "tests/unit/client/oidc/credentials_ut.cpp",
    "#include <future>\n",
    [
        (
            """    const bool requested = server.WaitRequests(2);
    const bool completed = pending.Wait(TDuration::Seconds(10));
    provider.reset();
    UNIT_ASSERT(requested);
    UNIT_ASSERT(completed);""",
            """    const bool requested = server.WaitRequests(2);
    const auto beganWait = OidcTraceUs();
    const bool completed = pending.Wait(TDuration::Seconds(10));
    std::fprintf(stderr, "OIDC future completed=%d at=%lld wait_us=%lld\\n",
        completed, OidcTraceUs(), OidcTraceUs() - beganWait);
    provider.reset();
    std::fprintf(stderr, "OIDC provider destroyed at=%lld\\n", OidcTraceUs());
    UNIT_ASSERT(requested);
    UNIT_ASSERT(completed);""",
        ),
    ],
)
