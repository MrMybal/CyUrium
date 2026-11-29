// SPDX-FileCopyrightText: 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <mutex>
namespace cyurium {
// SDL 3.2 and the Gecko launcher use Windows handle inheritance. Serialize their
// creation with SDK Process construction, which temporarily owns inheritable
// stdout/stderr pipe ends. An unrelated long-lived child must not keep those
// writers open after a short CyInstaller command exits.
inline std::mutex& process_spawn_mutex(){static std::mutex mutex;return mutex;}
}
