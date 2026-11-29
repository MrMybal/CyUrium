// SPDX-FileCopyrightText: 2026 Cyberalien
// SPDX-License-Identifier: GPL-3.0-only
#include <cymcp/mcp.hpp>
#include <iostream>
#include <stdexcept>
using namespace cymcp;
using namespace std::chrono_literals;
static void check(bool ok,const char* message){if(!ok)throw std::runtime_error(message);}
static Json probe(const std::string& url,std::chrono::milliseconds budget=10s){
    const auto found=probe_local_mcp(url,{},budget);
    return {{"status",found.status==LocalMcpStatus::active?"active":found.status==LocalMcpStatus::authentication_required?"authentication_required":"unverified"},
            {"name",found.name},{"version",found.version},{"advertised",found.advertised}};
}
int main(int argc,char** argv){try{
    if(argc==2){std::cout<<probe(argv[1]).dump()<<'\n';return 0;}
    // SDK compatibility fixtures only: these never change a browser profile.
    for(auto profile:{LocalAccessProfile::free,LocalAccessProfile::local_controlled,LocalAccessProfile::token_only,LocalAccessProfile::protected_access}){
        auto access=local_access_settings(profile);
        Registry registry(Policy([&](const CallContext&,const std::string&,const Json&){return access.control_operations?Decision::deny:Decision::allow;}));
        Operation op;op.name="fixture_write";op.description="In-memory compatibility check";op.input_schema={{"type","object"}};op.output_schema={{"type","object"}};op.handler=[](const Json&,const CallContext&){return Json{{"ok",true}};};registry.add(std::move(op));
        McpServer mcp(registry,"CyUrium discovery fixture");
        LocalMcpEndpoint endpoint;endpoint.name="CyUrium discovery fixture";endpoint.version=version;
        endpoint.requires_token=[&]{return access.require_token;};
        endpoint.handler=[&](const Json& request,const CallContext& context){return mcp.handle(request,context);};
        const auto token=random_token();
        LocalHttpServer server(token,[](const Json&,const CallContext&){return Json{{"sdk",true}};},4,provider_message_limit,endpoint);
        auto base="http://127.0.0.1:"+std::to_string(server.start());
        HttpRequest request;request.url=base+"/.well-known/cymcp";
        auto response=HttpClient().perform(request);auto metadata=parse_json(response.body);
        check(response.status==200&&metadata.at("requiresToken")==access.require_token,"Public identity must reflect the endpoint policy");
        check(metadata.size()==5&&response.body.find(token)==std::string::npos,"Metadata must exclude tools and credentials");
        // The authenticated probe makes multiple HTTP exchanges. Keep fixture
        // correctness independent of concurrent compiler/antivirus load.
        auto found=probe(base+"/mcp",10s);check(found.at("name")==endpoint.name,("Native SDK probe must discover the application: "+found.dump()).c_str());
        check(found.at("status")== (access.require_token?"authentication_required":"active"),"Probe must reflect authentication");
        request.url=base+"/v1";request.method="POST";request.body="{}";
        request.headers["Content-Type"]="application/json";
        check(HttpClient().perform(request).status==401,"MCP policy must not unlock SDK HTTP");
        request.headers["Authorization"]="Bearer "+token;
        check(HttpClient().perform(request).status==200,"SDK HTTP remains available with its credential");
        McpClient client(base+"/mcp",access.require_token?token:std::string());client.connect();
        const auto result=client.call_tool("fixture_write",Json::object());
        check(result.value("isError",false)==access.control_operations,"Registry policy must remain effective");
    }
    std::cout<<"Four isolated SDK profiles, discovery, authentication separation and registry policy passed\n";
    return 0;
}catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}}
