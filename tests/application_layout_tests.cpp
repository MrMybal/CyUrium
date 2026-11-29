// SPDX-FileCopyrightText: 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#include "application_layout.hpp"
#include <chrono>
#include <iostream>
using namespace cyurium;
namespace fs=std::filesystem;
int main(){
    const auto base=fs::temp_directory_path()/("cyurium-layout-"+std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    fs::create_directories(base/"original/_cyinstall/state");
    try{
        auto root=fs::weakly_canonical(base/"original");
        const auto write=[](const fs::path& file,const nlohmann::json& value){std::ofstream(file)<<value.dump();};
        int check=0;const auto expect=[&](bool value){++check;if(!value)throw std::runtime_error("Portable layout contract failed at check "+std::to_string(check));};
        expect(!ApplicationLayout(root).portable);
        write(root/"_cyinstall/portable.json",{{"portable_format",1},{"app_id",cyurium_app_id}});
        write(root/"_cyinstall/app-install.json",{{"portable",true},{"install_dir","."},{"app_id",cyurium_app_id}});
        nlohmann::json manifest={{"app",{{"id",cyurium_app_id}}},{"portable",{{"config","UserData/profile"},{"data","UserData/profile"},{"cache","UserData/profile/gecko-localdata"},{"logs","UserData/profile/logs"},{"preserve",{"profiles"}}}}};
        write(root/"_cyinstall/cyinstaller.json",manifest);
        expect(ApplicationLayout(root).profile==root/"UserData/profile");
        fs::rename(root,base/"moved");root=fs::weakly_canonical(base/"moved");
        expect(ApplicationLayout(root).profile==root/"UserData/profile");
        for(const auto* bad:{"../escape","/outside","C:/outside","UserData/../../escape","UserData\\outside"}){
            manifest["portable"]["config"]=bad;write(root/"_cyinstall/cyinstaller.json",manifest);
            bool rejected=false;try{ApplicationLayout layout(root);}catch(const std::exception&){rejected=true;}expect(rejected);
        }
        manifest["portable"]["config"]="UserData/profile";write(root/"_cyinstall/cyinstaller.json",manifest);
        write(root/"_cyinstall/portable.json",{{"portable_format",1},{"app_id","another.application"}});
        bool rejected=false;try{ApplicationLayout layout(root);}catch(const std::exception&){rejected=true;}expect(rejected);
        fs::remove(root/"_cyinstall/portable.json");
        rejected=false;try{ApplicationLayout layout(root);}catch(const std::exception&){rejected=true;}expect(rejected);
#ifndef _WIN32
        write(root/"_cyinstall/portable.json",{{"portable_format",1},{"app_id",cyurium_app_id}});
        fs::create_directories(base/"outside");fs::create_directory_symlink(base/"outside",root/"UserData");
        rejected=false;try{ApplicationLayout layout(root);}catch(const std::exception&){rejected=true;}expect(rejected);
#endif
        fs::remove_all(base);return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';fs::remove_all(base);return 1;}
}
