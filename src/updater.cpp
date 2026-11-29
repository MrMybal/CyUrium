// SPDX-FileCopyrightText: 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#include "updater.hpp"
#include "application_layout.hpp"
#include "process_spawn.hpp"
#include <cymcp/process.hpp>
#include <cerrno>
#include <fstream>
#include <mutex>
#include <optional>
#include <thread>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#else
#include <spawn.h>
#include <sys/wait.h>
#include <unistd.h>
extern char** environ;
#endif
namespace cyurium {
namespace {
using Json=nlohmann::json;
constexpr auto app_id="mrmybal.cyurium";
std::string utf8(const std::filesystem::path& p){auto s=p.u8string();return {s.begin(),s.end()};}
std::filesystem::path path(const std::string& s){return std::filesystem::path(std::u8string(reinterpret_cast<const char8_t*>(s.data()),s.size()));}
Json read_json(const std::filesystem::path& file){
    if(!std::filesystem::is_regular_file(file)||std::filesystem::file_size(file)>1024*1024)throw std::runtime_error("Métadonnées CyInstaller absentes ou invalides.");
    std::ifstream input(file);return Json::parse(input);
}
std::string quote(std::string_view arg){
    std::string out="\"";std::size_t slashes=0;
    for(char c:arg){if(c=='\\'){++slashes;continue;}out.append(c=='"'?slashes*2+1:slashes,'\\');slashes=0;out+=c;}
    out.append(slashes*2,'\\');return out+'"';
}
}
struct BrowserUpdater::Impl {
    std::filesystem::path root,profile,engine,ui;
    bool managed=false,portable=false,development=false,started=false,confirmed=false,confirm_sent=false,shutdown=false;
    bool manual=false,open_window=false,dirty=true,busy=false;
    Json state;
    std::thread worker;
    std::mutex mutex;
    struct Reply {std::string operation;int exit=-1;Json result;std::string error;};
    std::optional<Reply> reply;
    cymcp::Cancellation cancel;
    std::chrono::steady_clock::time_point automatic=std::chrono::steady_clock::time_point::max();
#ifdef _WIN32
    HANDLE window_job=nullptr;
#else
    pid_t window_pid=0;
#endif
    Impl(std::filesystem::path install,std::filesystem::path data,bool dev):root(std::filesystem::weakly_canonical(install)),profile(std::filesystem::absolute(data)),development(dev){
#ifdef _WIN32
        engine=root/"_cyinstall/cyinstall.exe";ui=root/"_cyinstall/cyinstall-ui.exe";
#else
        engine=root/"_cyinstall/cyinstall";ui=root/"_cyinstall/cyinstall-ui";
#endif
        state={{"provider","CyInstaller"},{"managed",false},{"status",development?"development":"unmanaged"},
               {"message",development?"Compilation de développement : recherches automatiques désactivées.":"Installer CyUrium avec le setup CyInstaller pour activer les mises à jour gérées."}};
        try{
            if(!std::filesystem::exists(root/"_cyinstall"))return;
            auto manifest=read_json(root/"_cyinstall/cyinstaller.json"),record=read_json(root/"_cyinstall/app-install.json");
            ApplicationLayout layout(root);portable=layout.portable;
            if(!std::filesystem::is_regular_file(engine)||!std::filesystem::is_regular_file(ui)||
               manifest.at("app").at("id")!=app_id||record.at("app_id")!=app_id||
               (!portable&&record.value("portable",false))||
               (!portable&&std::filesystem::weakly_canonical(path(record.at("install_dir").get<std::string>()))!=root))
                throw std::runtime_error("Moteur ou enregistrement CyInstaller incomplet. Utiliser Réparer ou le setup de confiance.");
            managed=true;state["managed"]=true;state["portable"]=portable;state["repository"]=manifest.at("source").at("github");state["channel"]=record.value("channel","stable");
            status(development?"development":"starting",development?"Compilation de développement : recherches automatiques désactivées.":"Validation du démarrage par CyInstaller…");
        }catch(const std::exception& e){status("repair_required",e.what());}
    }
    ~Impl(){cancel.cancel();if(worker.joinable())worker.join();
#ifdef _WIN32
        if(window_job)CloseHandle(window_job); // No KILL_ON_JOB_CLOSE: updates survive the browser.
#else
        if(window_pid){auto pid=window_pid;std::thread([pid]{int code;while(waitpid(pid,&code,0)<0&&errno==EINTR){};}).detach();}
#endif
    }
    void status(const std::string& value,const std::string& message){state["status"]=value;state["message"]=message;dirty=true;}
    void run(std::string operation,std::vector<std::string> arguments){
        if(busy)return;if(worker.joinable())worker.join();busy=true;
        cancel=cymcp::Cancellation{};cancel.deadline=cymcp::Clock::now()+std::chrono::seconds(120);
        worker=std::thread([this,operation=std::move(operation),arguments=std::move(arguments),token=cancel]{
            Reply output;output.operation=operation;
            try{
                cymcp::ProcessOptions options;options.executable=engine;options.cwd=engine.parent_path();
                options.arguments={"--json"};options.arguments.insert(options.arguments.end(),arguments.begin(),arguments.end());
                options.max_line_bytes=1024*1024;options.max_queue_bytes=2*1024*1024;
                std::unique_ptr<cymcp::Process> owned;
                {std::lock_guard spawn(process_spawn_mutex());owned=std::make_unique<cymcp::Process>(options);}
                auto& child=*owned;child.close_input();cymcp::ProcessLine line;
                while(child.next(line,token)){
                    if(line.stderr_stream){output.error+=line.text+'\n';if(output.error.size()>8192)output.error.erase(0,output.error.size()-8192);continue;}
                    auto event=Json::parse(line.text,nullptr,false);
                    if(event.is_object()&&event.value("type","")=="result")output.result=std::move(event);
                }
                output.exit=child.wait(token);
                if(!output.result.is_object()||output.result.value("v",0)!=1||output.result.value("code",-1)!=output.exit)
                    throw std::runtime_error("Réponse finale CyInstaller absente ou incohérente. "+output.error);
            }catch(const std::exception& error){output.exit=-1;output.error=error.what();}
            std::lock_guard lock(mutex);reply=std::move(output);
        });
    }
    bool window_running(){
#ifdef _WIN32
        if(!window_job)return false;JOBOBJECT_BASIC_ACCOUNTING_INFORMATION info{};
        if(QueryInformationJobObject(window_job,JobObjectBasicAccountingInformation,&info,sizeof(info),nullptr)&&info.ActiveProcesses)return true;
        CloseHandle(window_job);window_job=nullptr;return false;
#else
        if(!window_pid)return false;int code=0;if(waitpid(window_pid,&code,WNOHANG)==0)return true;window_pid=0;return false;
#endif
    }
    bool launch_window(bool rollback){
        std::vector<std::string> args=rollback?std::vector<std::string>{"startup"}:std::vector<std::string>{"update","ui"};
#ifdef _WIN32
        args.insert(args.end(),{"--wait-pid",std::to_string(GetCurrentProcessId())});
#else
        args.insert(args.end(),{"--wait-pid",std::to_string(getpid())});
#endif
        args.push_back("--relaunch");
        std::string relaunch;
        if(!portable)relaunch="--profile "+quote(utf8(profile));
        else{
            const ApplicationLayout layout(root);
            if(profile!=layout.profile)relaunch="--profile "+quote(utf8(layout_within(profile,root)?profile.lexically_relative(root):profile));
        }
        if(!relaunch.empty())args.insert(args.end(),{"--relaunch-args",relaunch});
#ifdef _WIN32
        std::string command=quote(utf8(ui));for(auto& arg:args)command+=' '+quote(arg);
        auto line=path(command).wstring();STARTUPINFOW startup{};startup.cb=sizeof(startup);PROCESS_INFORMATION child{};
        DWORD flags=CREATE_NO_WINDOW|CREATE_NEW_PROCESS_GROUP|CREATE_BREAKAWAY_FROM_JOB|CREATE_SUSPENDED;
        BOOL ok=CreateProcessW(ui.c_str(),line.data(),nullptr,nullptr,FALSE,flags,nullptr,ui.parent_path().c_str(),&startup,&child);
        if(!ok){line=path(command).wstring();ok=CreateProcessW(ui.c_str(),line.data(),nullptr,nullptr,FALSE,flags&~CREATE_BREAKAWAY_FROM_JOB,nullptr,ui.parent_path().c_str(),&startup,&child);}
        if(!ok)return false;auto job=CreateJobObjectW(nullptr,nullptr);
        if(!job||!AssignProcessToJobObject(job,child.hProcess)){TerminateProcess(child.hProcess,1);if(job)CloseHandle(job);CloseHandle(child.hThread);CloseHandle(child.hProcess);return false;}
        window_job=job;ResumeThread(child.hThread);CloseHandle(child.hThread);CloseHandle(child.hProcess);
#else
        auto executable=utf8(ui);std::vector<char*> argv={executable.data()};for(auto& arg:args)argv.push_back(arg.data());argv.push_back(nullptr);
        if(posix_spawn(&window_pid,executable.c_str(),nullptr,nullptr,argv.data(),environ)!=0){window_pid=0;return false;}
#endif
        return true;
    }
};
BrowserUpdater::BrowserUpdater(std::filesystem::path root,std::filesystem::path profile,bool development):impl_(std::make_unique<Impl>(std::move(root),std::move(profile),development)){}
BrowserUpdater::~BrowserUpdater()=default;
bool BrowserUpdater::shutdown_requested()const{return impl_->shutdown;}
bool BrowserUpdater::pump(BrowserServices& services,bool healthy){
    auto& p=*impl_;
    std::erase_if(services.commands,[&](const Json& command){
        auto type=command.value("type","");
        if(type=="update-check"){p.manual=true;return true;}
        if(type=="update-window"||type=="update-download"||type=="update-apply"){p.open_window=true;return true;}
        return false;
    });
    if(!p.managed||p.development){p.manual=p.open_window=false;}
    else{
        std::optional<Impl::Reply> reply;{std::lock_guard lock(p.mutex);reply.swap(p.reply);}
        if(reply){
            p.worker.join();p.busy=false;auto& r=*reply;p.state["result"]=r.result;p.state["exitCode"]=r.exit;p.state["operation"]=r.operation;
            if(r.exit!=0&&r.exit!=100&&r.exit!=102&&r.exit!=103)p.status("error",r.result.is_object()?r.result.value("message",r.error):r.error);
            else if(r.operation=="startup"){
                if(r.exit==103){if(p.launch_window(true)){p.shutdown=true;p.status("rollback","CyInstaller propose de revenir à la version précédente.");}else p.status("error","Impossible d’ouvrir la fenêtre de retour arrière CyInstaller.");}
                else{
                    p.started=true;
                    // The native new-tab page does not otherwise start Gecko.
                    // A managed startup must validate its services before confirm.
#ifdef _WIN32
                    services.request("services-refresh");
#endif
                    p.status("ready","CyInstaller actif.");
                }
            }else if(r.operation=="confirm"){
                p.confirmed=true;p.automatic=std::chrono::steady_clock::now();p.status("ready","Démarrage confirmé par CyInstaller.");
            }else p.status(r.exit==102?"staged":r.exit==100?"available":r.result.value("status",""),r.result.value("message","Recherche terminée."));
        }
        if(!p.busy&&!p.shutdown){
            const bool window=p.window_running();
            if(!p.started&&(p.state.value("status","")!="error"||p.manual||p.open_window)){
                p.manual=false;p.status("starting","Validation du démarrage par CyInstaller…");p.run("startup",{"startup"});
            }
            else if(p.manual&&!window){p.manual=false;p.status("checking","Recherche par CyInstaller…");p.run("check",{"check"});}
            else if(p.open_window&&!window&&p.started){
                p.open_window=false;
                if(p.launch_window(false))p.status("window_open","La fenêtre CyInstaller gère le téléchargement et l’installation. Vous pouvez continuer à naviguer.");
                else p.status("error","Impossible de lancer la fenêtre CyInstaller installée. Utiliser Réparer ou le setup de confiance.");
            }else if(p.started&&healthy&&!p.confirm_sent&&!window){p.confirm_sent=true;p.run("confirm",{"confirm"});}
            else if(p.confirmed&&!window&&std::chrono::steady_clock::now()>=p.automatic){
                p.automatic=std::chrono::steady_clock::now()+std::chrono::hours(24);p.status("checking","Recherche automatique par CyInstaller…");p.run("check",{"check","--auto"});
            }
            if(window)p.manual=p.open_window=false;
        }
    }
    if(!p.dirty)return false;p.dirty=false;services.state["update"]=p.state;return true;
}
}
