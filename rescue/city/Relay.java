import java.util.*;
import java.nio.charset.StandardCharsets;
import rescuecore2.messages.Command;
import rescuecore2.standard.components.StandardAgent;
import rescuecore2.standard.entities.*;
import rescuecore2.standard.messages.AKSpeak;
import rescuecore2.worldmodel.*;

/** Local positive control. No agent can see the scorer or other agents' state. */
public final class Relay extends StandardAgent<StandardEntity> {
    private final Set<EntityID> checked=new HashSet<>();
    private final Map<EntityID,Integer> alerts=new HashMap<>();
    private EntityID survey;
    protected EnumSet<StandardEntityURN> getRequestedEntityURNsEnum() {
        return EnumSet.of(StandardEntityURN.AMBULANCE_TEAM, StandardEntityURN.FIRE_BRIGADE,
            StandardEntityURN.POLICE_FORCE, StandardEntityURN.FIRE_STATION,
            StandardEntityURN.POLICE_OFFICE, StandardEntityURN.AMBULANCE_CENTRE);
    }

    private List<EntityID> route(EntityID start, Set<EntityID> ends, boolean search) {
        Map<EntityID,EntityID> prev=new HashMap<>();
        Queue<EntityID> q=new ArrayDeque<>();
        q.add(start);
        prev.put(start,null);
        while(!q.isEmpty()){
            EntityID cur=q.remove();
            Area a=(Area)model.getEntity(cur);
            if(ends.contains(cur) || (search && a.getStandardURN()==StandardEntityURN.BUILDING && !checked.contains(cur))){
                LinkedList<EntityID> path=new LinkedList<>();
                for(EntityID k=cur;k!=null;k=prev.get(k))path.addFirst(k);
                return path;
            }
            if(a instanceof Building && !cur.equals(start))continue;
            for(EntityID id:a.getNeighbours().stream().sorted(Comparator.comparingInt(EntityID::getValue)).toList()){
                if(!prev.containsKey(id)){prev.put(id,cur);q.add(id);}
            }
        }
        return List.of();
    }

    private void go(int t,List<EntityID> path) {
        if(path.size()>1)sendMove(t,path);
        else sendRest(t);
    }

    protected void think(int t, ChangeSet changed, Collection<Command> heard) {
        if(!(me() instanceof AmbulanceTeam || me() instanceof FireBrigade || me() instanceof PoliceForce)){sendRest(t);return;}
        EntityID here=((Human)me()).getPosition();
        if(t<=4){sendSubscribe(t,1);sendRest(t);return;}
        boolean scout=me() instanceof PoliceForce;
        if(model.getEntity(here) instanceof Building)checked.add(here);
        for(Command c:heard) if(!scout && c instanceof AKSpeak msg && msg.getChannel()==1){
            String payload=new String(msg.getContent(),StandardCharsets.US_ASCII);
            if(!payload.matches("[0-9]{5}"))continue;
            EntityID id=new EntityID(Integer.parseInt(payload));
            if(model.getEntity(id) instanceof Building && !checked.contains(id))alerts.put(id,t);
        }
        alerts.entrySet().removeIf(e->checked.contains(e.getKey()) || t-e.getValue()>35);
        for(StandardEntity e:model.getEntitiesOfType(StandardEntityURN.CIVILIAN)){
            Civilian v=(Civilian)e;
            if(!v.isPositionDefined())continue;
            if(getID().equals(v.getPosition())){
                if(model.getEntity(here) instanceof Refuge)sendUnload(t);
                else {
                    Set<EntityID> safe=new HashSet<>();
                    for(StandardEntity r:model.getEntitiesOfType(StandardEntityURN.REFUGE))safe.add(r.getID());
                    go(t,route(here,safe,false));
                }
                return;
            }
            if(!here.equals(v.getPosition()) || !(model.getEntity(here) instanceof Building) ||
                model.getEntity(here) instanceof Refuge || !v.isHPDefined() || v.getHP()<=0 ||
                !v.isBuriednessDefined())continue;
            if(scout){
                if(v.getBuriedness()>0){
                    sendSpeak(t,1,here.toString().getBytes(StandardCharsets.US_ASCII));
                    System.out.println("REPORT "+t+" "+getID()+" "+here);
                }
                continue;
            }
            if(v.getBuriedness()>0){
                if(me() instanceof FireBrigade)sendRescue(t,v.getID());
                else {dug.add(here); sendRest(t);}
                return;
            }
            if(me() instanceof FireBrigade)continue;
            if(v.isDamageDefined() && v.getDamage()>0 || dug.contains(here)){
                sendLoad(t,v.getID());return;
            }
        }
        if(!scout && !alerts.isEmpty()){
            List<EntityID> path=route(here,alerts.keySet(),false);
            if(path.size()>1 && path.size()<=17){
                System.out.println("DIVERT "+t+" "+getID()+" "+path.getLast());
                go(t,path);
                return;
            }
        }
        if(survey==null || checked.contains(survey)){
            List<EntityID> path=route(here,Set.of(),true);
            survey=path.isEmpty()?null:path.getLast();
        }
        if(survey==null)sendRest(t);
        else go(t,route(here,Set.of(survey),false));
    }
    private final Set<EntityID> dug=new HashSet<>();
}
