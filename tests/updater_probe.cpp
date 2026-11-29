// SPDX-FileCopyrightText: 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#include "updater.hpp"
#include <chrono>
#include <iostream>
#include <thread>
static int probe(const std::filesystem::path& root,const std::filesystem::path& profile,const std::string& action){
    cyurium::BrowserServices services;cyurium::BrowserUpdater updater(root,profile,action=="development");
    bool requested=false;const auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(125);
    while(std::chrono::steady_clock::now()<deadline){
        updater.pump(services,action=="confirm");auto state=services.state.value("update",nlohmann::json::object());
        if(!state.value("managed",false)||action=="development"||state.value("status","")=="error"||updater.shutdown_requested()){
            state["shutdownRequested"]=updater.shutdown_requested();std::cout<<state.dump()<<'\n';return 0;
        }
        const auto operation=state.value("operation","");
        if(operation=="startup"&&action=="startup"){std::cout<<state.dump()<<'\n';return 0;}
        if(operation=="confirm"&&action=="confirm"){std::cout<<state.dump()<<'\n';return 0;}
        if(operation=="check"&&action=="check"){std::cout<<state.dump()<<'\n';return 0;}
        if(operation=="startup"&&!requested){services.request(action=="window"?"update-window":"update-check");requested=true;}
        if(state.value("status","")=="window_open"){std::cout<<state.dump()<<'\n';return 0;}
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
    }
    std::cerr<<"Updater probe timeout\n";return 1;
}
#ifdef _WIN32
int wmain(int argc,wchar_t** argv){if(argc!=4)return 2;auto a=std::filesystem::path(argv[3]).u8string();return probe(argv[1],argv[2],{a.begin(),a.end()});}
#else
int main(int argc,char** argv){if(argc!=4)return 2;return probe(argv[1],argv[2],argv[3]);}
#endif
