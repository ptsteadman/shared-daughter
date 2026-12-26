package city;
import sample_team.module.complex.SampleSearch;
import adf.core.agent.develop.DevelopData;
import adf.core.agent.info.*;
import adf.core.agent.module.ModuleManager;
import rescuecore2.worldmodel.EntityID;

public class Explore extends SampleSearch {
    public Explore(AgentInfo ai,WorldInfo wi,ScenarioInfo si,ModuleManager mm,DevelopData dd){super(ai,wi,si,mm,dd);}
    @Override public EntityID getTarget() {
        EntityID goal=Dispatch.goals.get(agentInfo.getID());
        if(goal==null)return super.getTarget();
        System.out.println("SEARCH "+agentInfo.getTime()+" "+agentInfo.getID()+" "+goal);
        return goal;
    }
}
