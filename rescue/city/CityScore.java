import rescuecore2.Timestep;
import rescuecore2.standard.score.RSL21ScoreFunction;
import rescuecore2.standard.entities.*;
import rescuecore2.standard.messages.AKSpeak;
import rescuecore2.worldmodel.*;
import rescuecore2.messages.Command;
import java.util.*;

public final class CityScore extends RSL21ScoreFunction {
    private int last=-1;
    @Override
    public double score(WorldModel<? extends Entity> world, Timestep tick) {
        double value = super.score(world, tick);
        int t = tick.getTime();
        if (last==t) return value;
        last=t;
        int radio = 0, count = 0;
        Map<String,Integer> actions = new TreeMap<>();
        for (Command c : tick.getCommands()) {
            if (c instanceof AKSpeak s && s.getChannel()==1) {radio+=s.getContent().length; count++;}
            if (!(world.getEntity(c.getAgentID()) instanceof Civilian))
                actions.merge(c.getClass().getSimpleName(),1,Integer::sum);
        }
        System.out.println("CITY " + t + " " + value + " " + radio + " " + count + " " + actions);
        for (Entity e : world) {
            if(e instanceof Civilian c && c.isHPDefined())
                System.out.printf("CIV %d %d %d %d %d %d %d %d%n",t,c.getID().getValue(),c.getHP(),c.getDamage(),c.getBuriedness(),c.getPosition().getValue(),c.isXDefined()?c.getX():-1,c.isYDefined()?c.getY():-1);
            if(!(e instanceof AmbulanceTeam || e instanceof PoliceForce || e instanceof FireBrigade)) continue;
            ChangeSet view = tick.getAgentPerception(e.getID());
            if(view==null)continue;
            for (EntityID id : view.getChangedEntities()) {
                if(!(world.getEntity(id) instanceof Civilian)) continue;
                StringBuilder row=new StringBuilder("SEEN "+t+" "+e.getID().getValue()+" "+id.getValue());
                for (StandardPropertyURN key : List.of(StandardPropertyURN.HP,StandardPropertyURN.DAMAGE,StandardPropertyURN.BURIEDNESS,StandardPropertyURN.POSITION)) {
                    Property p=view.getChangedProperty(id,key.getURNId());
                    row.append(" ").append(p!=null && p.isDefined()?p.getValue():"-");
                }
                System.out.println(row);
            }
        }
        return value;
    }
}
