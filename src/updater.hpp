// SPDX-FileCopyrightText: 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include "browser_services.hpp"
#include <filesystem>
#include <memory>
namespace cyurium {
// Process adaptation only: CyInstaller owns discovery, trust, payloads and rollback.
class BrowserUpdater {
public:
    BrowserUpdater(std::filesystem::path root,std::filesystem::path profile,bool development=false);
    ~BrowserUpdater();
    bool pump(BrowserServices&,bool healthy);
    bool shutdown_requested() const;
private:
    struct Impl;std::unique_ptr<Impl> impl_;
};
}
