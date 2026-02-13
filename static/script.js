let current = 0;
let total = 20;
let timeLeft = 1200;
let submitted = false;

function initQuiz(){
    showQuestion(0);
    startTimer();

    document.querySelectorAll("input[type=radio]").forEach(radio=>{
        radio.addEventListener("change", function(){
            document.querySelectorAll(".pal-btn")[this.name].classList.add("answered");
        });
    });

    document.addEventListener("visibilitychange",()=>{
        if(document.hidden && !submitted){
            alert("Cheating detected! You are disqualified.");
            fetch("/cheat");
            window.location="/leaderboard";
        }
    });
}

function showQuestion(i){
    document.querySelectorAll(".question-block").forEach(q=>q.style.display="none");
    document.getElementById("q"+i).style.display="block";
    current=i;
}

function nextQuestion(){
    if(current<total-1) showQuestion(current+1);
}

function prevQuestion(){
    if(current>0) showQuestion(current-1);
}

function submitQuiz(){
    submitted=true;
    document.getElementById("quizForm").submit();
}

function startTimer(){
    let timer = setInterval(()=>{
        let m=Math.floor(timeLeft/60);
        let s=timeLeft%60;
        document.getElementById("timer").innerHTML=m+":"+(s<10?"0":"")+s;
        timeLeft--;
        if(timeLeft<0){
            clearInterval(timer);
            submitted=true;
            document.getElementById("quizForm").submit();
        }
    },1000);
}
