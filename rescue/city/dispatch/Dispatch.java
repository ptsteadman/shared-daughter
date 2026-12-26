package city;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import sample_team.module.complex.SampleHumanDetector;
import adf.core.agent.communication.MessageManager;
import adf.core.agent.develop.DevelopData;
import adf.core.agent.info.*;
import adf.core.agent.module.ModuleManager;
import rescuecore2.standard.entities.*;
import rescuecore2.worldmodel.EntityID;

public class Dispatch extends SampleHumanDetector {
    static final Map<EntityID, EntityID> goals=new ConcurrentHashMap<>();
    private final Set<EntityID> seen=new HashSet<>();
    private EntityID focus;
    private int last=-1;
    public Dispatch(AgentInfo ai,WorldInfo wi,ScenarioInfo si,ModuleManager mm,DevelopData dd){super(ai,wi,si,mm,dd);}
    private int distance(StandardEntity e) {return worldInfo.getDistance(agentInfo.me(),e);}
    private boolean target(Civilian c){
        return c.isPositionDefined() && c.isHPDefined() && c.getHP()>0 && c.isBuriednessDefined() && c.getBuriedness()>0
            && worldInfo.getEntity(c.getPosition()) instanceof Building;
    }
    @Override public Dispatch updateInfo(MessageManager m) {
        super.updateInfo(m);
        int t=agentInfo.getTime();
        EntityID me=agentInfo.getID();
        seen.addAll(worldInfo.getChanged().getChangedEntities());
        if(seen.contains(goals.get(me)))goals.remove(me);
        if(t==last || !(t==5||t==60||t==115||t==160))return this;
        last=t;
        focus=null;
        goals.remove(me);
        List<StandardEntity> options=new ArrayList<>();
        StringBuilder s=new StringBuilder();
        Comparator<StandardEntity> byDistance=Comparator.comparingInt(this::distance).thenComparingInt(e->e.getID().getValue());
        worldInfo.getEntitiesOfType(StandardEntityURN.CIVILIAN).stream().filter(e->target((Civilian)e)).sorted(byDistance).limit(5).forEach(options::add);
        // Sample near and farther buildings. Only use this unit's local world model.
        List<StandardEntity> buildings=new ArrayList<>(worldInfo.getEntitiesOfType(StandardEntityURN.BUILDING));
        buildings.removeIf(e->seen.contains(e.getID()));
        buildings.sort(byDistance);
        for(int i: new int[]{0,2,6,16,40}) if(i<buildings.size())options.add(buildings.get(i));
        for(int i=0;i<options.size();i++){
            StandardEntity e=options.get(i);
            s.append(i).append(" site=").append(e instanceof Civilian c ? c.getPosition().getValue() : e.getID().getValue()).append(" distance_m=").append(distance(e)/1000);
            if(e instanceof Civilian c) s.append(" trapped HP=").append(c.getHP()).append(" damage=").append(c.isDamageDefined()?c.getDamage():-1).append(" buried=").append(c.getBuriedness());
            else if(e instanceof Building b) s.append(" search area=").append(b.isGroundAreaDefined()?b.getGroundArea():-1).append(" floors=").append(b.isFloorsDefined()?b.getFloors():-1);
            s.append("\n");
        }
        String k=t+"-"+me.getValue();
        Path dir=Path.of("..","logs");
        try{
            Path tmp=dir.resolve(k+".tmp"), answer=dir.resolve(k+".choice");
            Files.writeString(tmp,s);
            Files.move(tmp,dir.resolve(k+".view"));
            for(int i=0;i<1600 && !Files.exists(answer);i++)Thread.sleep(50);
            int index=Integer.parseInt(Files.readString(answer).trim());
            StandardEntity e=options.get(index);
            if(e instanceof Civilian)focus=e.getID();
            else goals.put(me,e.getID());
            System.out.println("DECISION "+k+" "+index+" "+e.getID().getValue());
        }catch(Exception ex){System.out.println("FALLBACK "+k+" "+ex);}
        return this;
    }
    @Override public EntityID getTarget(){
        if(agentInfo.someoneOnBoard()==null && focus!=null && target((Civilian)worldInfo.getEntity(focus))){
            System.out.println("FOCUS "+agentInfo.getTime()+" "+agentInfo.getID()+" "+focus);
            return focus;
        }
        return super.getTarget();
    }
}
