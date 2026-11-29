// SPDX-FileCopyrightText: 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include "json.hpp"
#include <filesystem>
#include <fstream>
#include <stdexcept>
namespace cyurium {
inline constexpr auto cyurium_app_id="mrmybal.cyurium";
inline nlohmann::json layout_json(const std::filesystem::path& file){
    if(!std::filesystem::is_regular_file(file)||std::filesystem::file_size(file)>1024*1024)
        throw std::runtime_error("Métadonnées CyInstaller absentes ou invalides.");
    std::ifstream input(file);return nlohmann::json::parse(input);
}
inline bool layout_within(const std::filesystem::path& child,const std::filesystem::path& root){
    auto a=child.begin();for(auto b=root.begin();b!=root.end();++b,++a)if(a==child.end()||*a!=*b)return false;
    return a!=child.end();
}
inline std::filesystem::path portable_path(const std::filesystem::path& root,const std::string& name){
    const auto relative=std::filesystem::path(std::u8string(reinterpret_cast<const char8_t*>(name.data()),name.size()));
    if(name.empty()||name.find_first_of("\\:{}*?\"<>|")!=name.npos||relative.is_absolute()||relative.has_root_name())
        throw std::runtime_error("Chemin portable invalide.");
    for(const auto& part:relative)if(part=="."||part=="..")throw std::runtime_error("Chemin portable invalide.");
    const auto resolved=std::filesystem::weakly_canonical(root/relative);
    if(!layout_within(resolved,root))throw std::runtime_error("Le dossier portable sort de la racine de l’application.");
    return resolved;
}
struct ApplicationLayout {
    std::filesystem::path root,profile;
    bool portable=false;
    explicit ApplicationLayout(const std::filesystem::path& base):root(std::filesystem::weakly_canonical(std::filesystem::absolute(base))){
        const auto engine=root/"_cyinstall";
        if(!std::filesystem::exists(engine/"portable.json")){
            bool portable_record=false;
            const auto file=engine/"app-install.json";
            if(std::filesystem::is_regular_file(file)&&std::filesystem::file_size(file)<=1024*1024){
                std::ifstream input(file);const auto record=nlohmann::json::parse(input,nullptr,false);
                portable_record=record.is_object()&&record.value("portable",false);
            }
            if(portable_record||std::filesystem::exists(root/"CyInstallerUpdate.exe")||std::filesystem::exists(root/"CyInstallerUpdate"))
                throw std::runtime_error("Copie portable incomplète : restaurer son archive en conservant UserData.");
            return;
        }
        if(!layout_within(std::filesystem::weakly_canonical(engine),root)||
           !layout_within(std::filesystem::weakly_canonical(engine/"state"),root))throw std::runtime_error("État portable hors de sa copie.");
        const auto marker=layout_json(engine/"portable.json"),record=layout_json(engine/"app-install.json"),manifest=layout_json(engine/"cyinstaller.json");
        if(marker.value("portable_format",0)!=1||marker.value("app_id","")!=cyurium_app_id||
           !record.value("portable",false)||record.value("install_dir","")!="."||record.value("app_id","")!=cyurium_app_id||
           manifest.at("app").at("id")!=cyurium_app_id)throw std::runtime_error("Cette copie portable est incomplète ou appartient à une autre application.");
        for(const auto* key:{"config","data","cache","logs"})portable_path(root,manifest.at("portable").at(key).get<std::string>());
        for(const auto& name:manifest.at("portable").value("preserve",nlohmann::json::array()))portable_path(root,name.get<std::string>());
        profile=portable_path(root,manifest.at("portable").at("config").get<std::string>());portable=true;
    }
};
}
