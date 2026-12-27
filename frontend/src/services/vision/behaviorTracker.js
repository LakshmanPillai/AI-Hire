// ---------------------------------------------
// AIHire Behavior Tracker
// ---------------------------------------------

class BehaviorTracker {
  constructor() {
    this.reset();
  }

  reset() {
    this.segments=[]
    this.research=false
    this.start=null
    this.rows=[]
    this.slot=-1
    this.anchor=null
    this.steady=0
    this.windows=0
    this.totalFrames = 0;

    this.blinkCount = 0;

    this.previousBlink = false;

    this.eyeContactFrames = 0;

    this.smileFrames = 0;

    this.speakingFrames = 0;

    this.headMovement = 0;

    this.previousYaw = null;

    this.previousPitch = null;

    this.previousRoll = null;
  }

  update(features,now=performance.now()) {
    if (!features) return;

    this.totalFrames++;
    if(this.research){
    if(this.start===null)this.start=now
    if(now-this.start>=10000){
      if(this.rows.length>=20){
        const columns=this.rows[0].map((_,i)=>this.rows.map(row=>row[i]))
        const mean=xs=>xs.reduce((a,b)=>a+b,0)/xs.length
        const means=columns.map(mean)
        const std=columns.map((xs,i)=>Math.sqrt(mean(xs.map(x=>(x-means[i])**2))))
        this.segments=[...this.segments.slice(-359),[...means,...std].map(x=>Number(x.toFixed(7)))]
      }
      this.start=now
      this.rows=[]
      this.slot=-1
    }
    const slot=Math.floor((now-this.start)/250)
    if(slot!==this.slot && features.sample?.length===15 && features.sample.every(x=>Number.isFinite(x)&&x>=0&&x<=1)){
      this.rows.push(features.sample)
      this.slot=slot
    }
    }
    const pose=[features.headYaw,features.headPitch,features.headRoll]
    if(features.poseValid && pose.every(Number.isFinite)){
      if(!this.anchor || now-this.anchor.at>850)this.anchor={at:now,pose}
      if(now-this.anchor.at>=500){
        const delta=pose.map((a,i)=>Math.abs(((a-this.anchor.pose[i]+540)%360)-180))
        this.windows++
        if(Math.max(...delta)<=5)this.steady++
        this.anchor={at:now,pose}
      }
    }else this.anchor=null

    // -----------------------------
    // Blink Detection
    // -----------------------------

    const blinking =
      features.leftBlink > 0.6 ||
      features.rightBlink > 0.6;

    if (
      blinking &&
      !this.previousBlink
    ) {
      this.blinkCount++;
    }

    this.previousBlink = blinking;

    // -----------------------------
    // Eye Contact
    // -----------------------------

    if (
      Math.abs(features.headYaw) < 10 &&
      Math.abs(features.headPitch) < 10
    ) {
      this.eyeContactFrames++;
    }

    // -----------------------------
    // Smile
    // -----------------------------

    if (
      features.smileScore > 0.25
    ) {
      this.smileFrames++;
    }

    // -----------------------------
    // Speaking
    // -----------------------------

    if (
      features.jawOpen > 0.15
    ) {
      this.speakingFrames++;
    }

    // -----------------------------
    // Head Movement
    // -----------------------------

    if (
      this.previousYaw !== null
    ) {
      const movement =
        Math.abs(
          features.headYaw -
            this.previousYaw
        ) +
        Math.abs(
          features.headPitch -
            this.previousPitch
        ) +
        Math.abs(
          features.headRoll -
            this.previousRoll
        );

      this.headMovement +=
        movement;
    }

    this.previousYaw =
      features.headYaw;

    this.previousPitch =
      features.headPitch;

    this.previousRoll =
      features.headRoll;
  }

  getSummary() {
    if (
      this.totalFrames === 0
    ) {
      return null;
    }

    return {
      windows:this.segments,
      steadyPercentage:this.windows>=4?Number((100*this.steady/this.windows).toFixed(1)):null,
      totalFrames:
        this.totalFrames,

      blinkCount:
        this.blinkCount,

      eyeContact:
        (
          (this.eyeContactFrames /
            this.totalFrames) *
          100
        ).toFixed(1),

      smilePercentage:
        (
          (this.smileFrames /
            this.totalFrames) *
          100
        ).toFixed(1),

      speakingPercentage:
        (
          (this.speakingFrames /
            this.totalFrames) *
          100
        ).toFixed(1),

      headMovement:
        Number(
          this.headMovement.toFixed(
            2
          )
        ),
    };
  }
}

export default new BehaviorTracker();