#include <iostream>
#include <string>
#include <string_view>
#include <vector>
#include <array>
#include <stdexcept>
int main(){
 std::ios::sync_with_stdio(false); std::cin.tie(nullptr);
 std::array<std::string_view,4> names={"TIMESTAMP","InvPDC_kW_Avg","InvPAC_kW_Avg","AmbTemp_C_Avg"};
 std::string line; std::array<int,4> inds={-1,-1,-1,-1}; long rows=0,headers=0;
 std::cout<<"TIMESTAMP,InvPDC_kW_Avg,InvPAC_kW_Avg,AmbTemp_C_Avg\n";
 while(std::getline(std::cin,line)){
   if(!line.empty()&&line.back()=='\r')line.pop_back();
   if(line.empty())continue;
   bool header=line.rfind("TIMESTAMP,",0)==0;
   std::array<std::string_view,4> values{}; std::string_view sv(line);size_t b=0;int i=0;
   if(header){inds={-1,-1,-1,-1};headers++;}
   while(b<=sv.length()){
     size_t e=sv.find(',',b);if(e==std::string_view::npos)e=sv.length();
     auto token=sv.substr(b,e-b);
     for(int j=0;j<4;j++){if(header&&token==names[j])inds[j]=i;else if(!header&&inds[j]==i)values[j]=token;}
     if(e==sv.length())break;
     if(!header && i>=std::max(std::max(inds[0],inds[1]),std::max(inds[2],inds[3])))break;
     b=e+1;i++;
   }
   if(header){for(int k:inds)if(k<0)throw std::runtime_error("missing header");continue;}
   if(inds[0]<0||values[0].size()!=25||values[0].substr(19)!="-05:00")throw std::runtime_error("invalid timestamp");
   for(int j=0;j<4;j++){if(j)std::cout<<',';std::cout<<values[j];}std::cout<<'\n';rows++;
 }
 std::cerr<<"headers="<<headers<<" rows="<<rows<<"\n";
}
